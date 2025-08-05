#!/usr/bin/env python3
# 🏢 Admin Bilanse Blueprint - Admin dashboard for monthly billing
# Separate file for admin billing management

from flask import Blueprint, render_template, jsonify, request
import logging
from datetime import datetime
from services.monthly_balance_calculator import monthly_calculator
from services.system_memory_wrapper import get_system_memory

# Create blueprint
admin_bilanse_bp = Blueprint('admin_bilanse', __name__)

logger = logging.getLogger(__name__)

@admin_bilanse_bp.route('/admin/bilanse')
def admin_dashboard():
    """Admin dashboard - przegląd wszystkich ajentów i bilansów"""
    from flask import g, redirect, url_for, flash
    if not g.get('user'):
        return redirect(url_for('auth.login'))
    if g.user.get('role') not in ['admin', 'centrala']:
        flash('Brak uprawnień do panelu administracyjnego', 'danger')
        return redirect(url_for('main.index'))
        
    memory = get_system_memory()
    ajenci = memory.get_ajenci()
    return render_template('admin/bilanse_dashboard.html', ajenci=ajenci)

@admin_bilanse_bp.route('/admin/bilanse/agent/<int:agent_id>')
def agent_details(agent_id):
    """Szczegóły ajenta - full breakdown jak u Aleksandry"""
    from flask import g
    if not g.get('user'):
        return jsonify({'error': 'Brak autoryzacji'}), 401
        
    memory = get_system_memory()
    agent = memory.get_ajent(agent_id)
    
    if not agent:
        return render_template('error.html', 
                             error_title="Ajent nie znaleziony",
                             error_message=f"Nie znaleziono ajenta o ID {agent_id}")
    
    return render_template('admin/agent_details.html', agent=agent)

# === API ENDPOINTS ===

@admin_bilanse_bp.route('/api/admin/bilanse/calculate-all/<period>')
def calculate_all_balances(period):
    """
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
    Oblicza bilanse dla wszystkich aktywnych ajentów za okres
    
    Args:
        period: Okres w formacie "15.06.25-14.07.25"
    """
    try:
        logger.info(f"🧮 Admin: Obliczanie bilansów wszystkich ajentów za {period}")
        
        memory = get_system_memory()
        all_agents = memory.get_ajenci()
        
        results = []
        total_revenues = 0.0
        total_costs = 0.0
        total_balance = 0.0
        total_invoices = 0
        
        for agent in all_agents:
            if not agent.get('active', True):
                continue  # Pomiń nieaktywnych
            
            agent_id = agent.get('id')
            agent_name = f"{agent['firstName']} {agent['lastName']}"
            
            # Oblicz bilans ajenta
            balance_data = monthly_calculator.calculate_agent_balance(agent_id, period)
            
            if 'error' not in balance_data:
                # Calculate total rooms for agent
                total_rooms = sum(bu.get('roomCount', 0) for bu in agent.get('businessUnits', []))
                
                # Dodaj do wyników
                summary = {
                    'agent_id': agent_id,
                    'agent_name': agent_name,
                    'city': agent.get('city', ''),
                    'business_units_count': len(agent.get('businessUnits', [])),
                    'total_rooms': total_rooms,
                    'billing_mode': agent.get('billingMode', 'separate'),
                    'total_revenues': balance_data.get('total_balance', 0) + balance_data.get('total_costs', 0),  # Przychody
                    'total_costs': 0.0,  # TODO: Extract from balance_data
                    'monthly_balance': balance_data.get('total_balance', 0),
                    'invoices_to_generate': balance_data.get('invoices_to_generate', 0),
                    'period': period,
                    'calculation_date': datetime.now().isoformat(),
                    'full_data': balance_data  # Pełne dane do drill-down
                }
                
                # Extract costs from balance data
                if 'balances' in balance_data:
                    costs = 0.0
                    revenues = 0.0
                    for bal in balance_data['balances']:
                        if 'business_unit_details' in bal:
                            for bu in bal['business_unit_details']:
                                costs += bu.get('total_costs', 0)
                                revenues += bu.get('total_revenues', 0)
                        else:
                            costs += bal.get('total_costs', 0)
                            revenues += bal.get('total_revenues', 0)
                    
                    summary['total_costs'] = costs
                    summary['total_revenues'] = revenues
                
                results.append(summary)
                
                # Dodaj do sum
                total_revenues += summary['total_revenues']
                total_costs += summary['total_costs']
                total_balance += summary['monthly_balance']
                total_invoices += summary['invoices_to_generate']
            
            else:
                logger.warning(f"⚠️ Błąd bilansowania ajenta {agent_name}: {balance_data['error']}")
        
        # Sortuj po bilansie (malejąco)
        results.sort(key=lambda x: x['monthly_balance'], reverse=True)
        
        return jsonify({
            'success': True,
            'period': period,
            'summary': {
                'agents_processed': len(results),
                'total_revenues': round(total_revenues, 2),
                'total_costs': round(total_costs, 2),
                'total_balance': round(total_balance, 2),
                'total_invoices': total_invoices,
                'calculation_date': datetime.now().isoformat()
            },
            'agents': results
        })
        
    except Exception as e:
        error_msg = f"Błąd obliczania bilansów wszystkich ajentów: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return jsonify({'error': error_msg}), 500

@admin_bilanse_bp.route('/api/admin/bilanse/agent/<int:agent_id>/period/<period>/details')
def get_agent_balance_details(agent_id, period):
    """
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
    Pobiera szczegółowy bilans ajenta (drill-down)
    
    Args:
        agent_id: ID ajenta
        period: Okres rozliczeniowy
    """
    try:
        logger.info(f"📊 Admin: Szczegóły bilansu ajenta {agent_id} za {period}")
        
        balance_data = monthly_calculator.calculate_agent_balance(agent_id, period)
        
        if 'error' in balance_data:
            return jsonify({'error': balance_data['error']}), 400
        
        # Dodaj info o agencie
        memory = get_system_memory()
        agent = memory.get_ajent(agent_id)
        
        if agent:
            balance_data['agent_info'] = {
                'firstName': agent.get('firstName'),
                'lastName': agent.get('lastName'),
                'email': agent.get('email'),
                'city': agent.get('city'),
                'billing_mode': agent.get('billing_mode', 'separate')
            }
        
        return jsonify({
            'success': True,
            'data': balance_data
        })
        
    except Exception as e:
        error_msg = f"Błąd pobierania szczegółów bilansu: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return jsonify({'error': error_msg}), 500

@admin_bilanse_bp.route('/api/admin/bilanse/recalculate', methods=['POST'])
def recalculate_balances():
    """
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
    Manual trigger - przelicz bilanse ponownie
    Używane gdy admin chce odświeżyć dane po dodaniu faktur lub poprawkach
    """
    try:
        data = request.get_json()
        period = data.get('period')
        agent_ids = data.get('agent_ids', [])  # Jeśli puste = wszyscy
        
        if not period:
            return jsonify({'error': 'Brak okresu rozliczeniowego'}), 400
        
        logger.info(f"🔄 Admin: Ręczne przeliczenie bilansów za {period}")
        
        memory = get_system_memory()
        
        if not agent_ids:
            # Wszyscy aktywni ajenci
            all_agents = memory.get_ajenci()
            agent_ids = [a['id'] for a in all_agents if a.get('active', True)]
        
        recalculated = []
        errors = []
        
        for agent_id in agent_ids:
            try:
                balance_data = monthly_calculator.calculate_agent_balance(agent_id, period)
                
                if 'error' not in balance_data:
                    # Zapisz bilanse
                    for balance in balance_data.get('balances', []):
                        monthly_calculator.save_monthly_balance(balance)
                    
                    recalculated.append({
                        'agent_id': agent_id,
                        'agent_name': balance_data.get('agent_name'),
                        'balance': balance_data.get('total_balance', 0),
                        'invoices': balance_data.get('invoices_to_generate', 0)
                    })
                else:
                    errors.append({
                        'agent_id': agent_id,
                        'error': balance_data['error']
                    })
                    
            except Exception as e:
                errors.append({
                    'agent_id': agent_id,
                    'error': str(e)
                })
        
        return jsonify({
            'success': True,
            'period': period,
            'recalculated': recalculated,
            'errors': errors,
            'recalculated_count': len(recalculated),
            'errors_count': len(errors)
        })
        
    except Exception as e:
        error_msg = f"Błąd ręcznego przeliczenia: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return jsonify({'error': error_msg}), 500

@admin_bilanse_bp.route('/api/admin/bilanse/status/<period>')
def get_billing_status(period):
    """
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
    Status rozliczenia - czy przychody wgrane, faktury kompletne etc.
    """
    try:
        # TODO: Implement proper status checking
        # For now return mock status
        
        from services.revenue_service import get_revenue_service
        revenue_service = get_revenue_service()
        
        # Sprawdź czy są przychody za okres
        revenue_summary = revenue_service.get_revenue_summary(period)
        has_revenues = len(revenue_summary.get('agents', {})) > 0
        
        # Sprawdź czy są obliczone bilanse
        existing_balances = monthly_calculator.get_balances_for_period(period)
        has_balances = len(existing_balances) > 0
        
        # Liczba dni do 20. (mock calculation)
        # TODO: Implement proper date calculation
        days_to_billing = 5  # Mock value
        
        status = {
            'period': period,
            'revenues_uploaded': has_revenues,
            'balances_calculated': has_balances,
            'days_to_billing': days_to_billing,
            'ready_for_billing': has_revenues and has_balances,
            'last_check': datetime.now().isoformat()
        }
        
        return jsonify({
            'success': True,
            'status': status
        })
        
    except Exception as e:
        error_msg = f"Błąd sprawdzania statusu: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return jsonify({'error': error_msg}), 500

@admin_bilanse_bp.route('/api/agent/<int:agent_id>/period/<period>')
def get_agent_period_details(agent_id, period):
    """
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
    API endpoint - zwraca szczegóły okresu dla ajenta
    
    Returns:
        JSON z breakdown przychodów, kosztów i bilansem
    """
    try:
        from services.system_memory_wrapper import get_system_memory
        memory = get_system_memory()
        agent = memory.get_ajent(agent_id)
        
        if not agent:
            return jsonify({'error': f'Nie znaleziono ajenta o ID {agent_id}'}), 404
        
        # Get balance details for period
        balance_data = monthly_calculator.calculate_agent_balance(agent_id, period)
        
        if 'error' in balance_data:
            return jsonify({'error': balance_data['error']}), 500
        
        # Calculate period dates
        try:
            # Parse period format: "15.06.25-14.07.25"
            start_part, end_part = period.split('-')
            start_day, start_month, start_year = start_part.split('.')
            end_day, end_month, end_year = end_part.split('.')
            
            # Determine if period is closed (past periods are closed)
            from datetime import datetime
            today = datetime.now()
            current_period = f"15.{today.month:02d}.{str(today.year)[-2:]}"
            
            is_closed = not period.startswith(current_period)
            
            period_info = {
                'period': period,
                'start_date': f"{start_day}.{start_month}.20{start_year}",
                'end_date': f"{end_day}.{end_month}.20{end_year}",
                'is_closed': is_closed
            }
        except:
            period_info = {
                'period': period,
                'start_date': '',
                'end_date': '',
                'is_closed': True
            }
        
        return jsonify({
            'success': True,
            'agent': {
                'id': agent['id'],
                'name': f"{agent['firstName']} {agent['lastName']}",
                'city': agent.get('city', ''),
                'business_units': len(agent.get('businessUnits', []))
            },
            'period_info': period_info,
            'balance_details': balance_data
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania szczegółów okresu {period} dla ajenta {agent_id}: {e}")
        return jsonify({'error': str(e)}), 500

@admin_bilanse_bp.route('/api/user/permissions')
def get_user_permissions():
    """
    API endpoint - zwraca uprawnienia aktualnie zalogowanego usera
    
    Returns:
        JSON z informacjami o uprawnieniach
    """
    try:
        from flask import g
        
        if not g.get('user'):
            return jsonify({'error': 'Nie zalogowany'}), 401
        
        user = g.user
        user_role = user.get('role', 'user')
        
        # Define billing permissions based on role
        permissions = {
            'can_view_billing': user_role in ['admin', 'centrala', 'agent'],
            'can_edit_billing': user_role in ['admin', 'centrala'],
            'can_manual_corrections': user_role in ['admin'],
            'can_view_all_agents': user_role in ['admin', 'centrala'],
            'can_view_own_data': True,
            'agent_id': None,  # Will be set if user is an agent
            'role': user_role,
            'username': user.get('username', ''),
            'full_name': user.get('full_name', '')
        }
        
        # If user is an agent, get their agent_id
        if user_role == 'agent':
            # First try to get agent_id from user data (new registrations)
            permissions['agent_id'] = user.get('agent_id')
            
            # If not found, try to match from system_memory (legacy)
            if not permissions['agent_id']:
                from services.system_memory_wrapper import get_system_memory
                memory = get_system_memory()
                agents = memory.get_ajenci()
                
                # Match by email or username
                user_email = user.get('email', '')
                user_name = user.get('username', '')
                
                for agent in agents:
                    if (agent.get('email') == user_email or 
                        agent.get('firstName', '').lower() == user_name.lower()):
                        permissions['agent_id'] = agent.get('id')
                        break
        
        return jsonify({
            'success': True,
            'permissions': permissions
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania uprawnień: {e}")
        return jsonify({'error': str(e)}), 500
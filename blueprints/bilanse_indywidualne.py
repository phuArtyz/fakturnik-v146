#!/usr/bin/env python3
# 🏢 Bilanse Indywidualne Blueprint - Individual agent billing view
# Separate page for quick agent selection and billing overview

from flask import Blueprint, render_template, jsonify, request
import logging
from datetime import datetime
from services.monthly_balance_calculator import monthly_calculator
from services.system_memory_wrapper import get_system_memory

# Create blueprint
bilanse_indywidualne_bp = Blueprint('bilanse_indywidualne', __name__)

logger = logging.getLogger(__name__)

@bilanse_indywidualne_bp.route('/bilanse-indywidualne')
def individual_balances():
    """Bilanse indywidualne - quick agent selector"""
    from flask import g, redirect, url_for
    if not g.get('user'):
        return redirect(url_for('auth.login'))
    
    memory = get_system_memory()
    ajenci = memory.get_ajenci()
    
    # Sort agents by city then name for better UX
    ajenci_sorted = sorted(ajenci, key=lambda x: (x.get('city', ''), x.get('firstName', '')))
    
    return render_template('bilanse/indywidualne.html', ajenci=ajenci_sorted)

@bilanse_indywidualne_bp.route('/api/bilanse-indywidualne/agent/<int:agent_id>')
def get_individual_agent_balance(agent_id):
    """
    API endpoint - pobiera pełne dane ajenta do wyświetlenia
    
    Returns:
        JSON z danymi ajenta i jego bilansami za ostatnie okresy
    """
    from flask import g
    if not g.get('user'):
        return jsonify({'error': 'Brak autoryzacji'}), 401
        
    try:
        from services.system_memory_wrapper import get_system_memory
        memory = get_system_memory()
        agent = memory.get_ajent(agent_id)
        
        if not agent:
            return jsonify({'error': f'Nie znaleziono ajenta o ID {agent_id}'}), 404
        
        # Get current billing period
        today = datetime.now()
        current_period = f"15.{today.month:02d}.{str(today.year)[-2:]}-14.{(today.month % 12) + 1:02d}.{str(today.year)[-2:]}"
        
        # Get balance for current period
        balance_data = monthly_calculator.calculate_agent_balance(agent_id, current_period)
        
        # Get historical periods (last 24 months for full history)
        historical_periods = []
        for i in range(1, 25):  # Last 24 months
            # Calculate previous periods
            prev_month = today.month - i
            prev_year = today.year
            if prev_month <= 0:
                prev_month += 12
                prev_year -= 1
            
            next_month = prev_month + 1
            next_year = prev_year
            if next_month > 12:
                next_month = 1
                next_year += 1
            
            period = f"15.{prev_month:02d}.{str(prev_year)[-2:]}-14.{next_month:02d}.{str(next_year)[-2:]}"
            historical_periods.append(period)
        
        # Get balances for historical periods (all periods)
        historical_balances = []
        for period in historical_periods:
            try:
                hist_balance = monthly_calculator.calculate_agent_balance(agent_id, period)
                if 'error' not in hist_balance and hist_balance.get('balances'):
                    # Only add periods that have actual data
                    total_revenues = sum(b.get('total_revenues', 0) for b in hist_balance.get('balances', []))
                    total_costs = sum(b.get('total_costs', 0) for b in hist_balance.get('balances', []))
                    
                    if total_revenues > 0 or total_costs > 0:  # Only periods with actual activity
                        historical_balances.append({
                            'period': period,
                            'total_balance': hist_balance.get('total_balance', 0),
                            'total_revenues': total_revenues,
                            'total_costs': total_costs
                        })
            except:
                continue  # Skip if no data for period
        
        # Calculate business units summary
        business_units_summary = []
        total_rooms = 0
        for bu in agent.get('businessUnits', []):
            total_rooms += bu.get('roomCount', 0)
            business_units_summary.append({
                'name': bu.get('name', ''),
                'lokal': bu.get('lokal', ''),
                'rooms': bu.get('roomCount', 0),
                'csv_id': bu.get('csvId', '')
            })
        
        return jsonify({
            'success': True,
            'agent': {
                'id': agent['id'],
                'firstName': agent['firstName'],
                'lastName': agent['lastName'],
                'fullName': f"{agent['firstName']} {agent['lastName']}",
                'email': agent.get('email', ''),
                'city': agent.get('city', ''),
                'billingMode': agent.get('billingMode', 'separate'),
                'active': agent.get('active', True),
                'business_units_count': len(agent.get('businessUnits', [])),
                'total_rooms': total_rooms,
                'business_units': business_units_summary
            },
            'current_period': {
                'period': current_period,
                'balance_data': balance_data
            },
            'historical_balances': historical_balances,
            'calculation_date': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania bilansów indywidualnych dla ajenta {agent_id}: {e}")
        return jsonify({'error': str(e)}), 500

@bilanse_indywidualne_bp.route('/api/bilanse-indywidualne/agent/<int:agent_id>/period/<period>')
def get_individual_agent_period(agent_id, period):
    """
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
    API endpoint - pobiera szczegóły konkretnego okresu dla ajenta
    """
    try:
        balance_data = monthly_calculator.calculate_agent_balance(agent_id, period)
        
        if 'error' in balance_data:
            return jsonify({'error': balance_data['error']}), 400
        
        return jsonify({
            'success': True,
            'period': period,
            'agent_id': agent_id,
            'balance_data': balance_data
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania okresu {period} dla ajenta {agent_id}: {e}")
        return jsonify({'error': str(e)}), 500
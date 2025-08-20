#!/usr/bin/env python3
# 👔 Ajenci Blueprint - Agents management
# Fakturnik v1.3 - Dedicated blueprint for agents without url_prefix

from flask import Blueprint, render_template, jsonify, request, current_app, flash, redirect, url_for, g
import logging
from datetime import datetime

# Configuration and services
from services.system_memory import get_system_memory
from services.system_database_service import get_database_service
from services.database_cost_service import database_cost_service
from services.billing_service_v2 import get_billing_service_v2

# Create blueprint WITHOUT url_prefix for clean URLs
ajenci_bp = Blueprint('ajenci', __name__)

logger = logging.getLogger(__name__)

@ajenci_bp.route('/ajenci')
def ajenci_page():
    """Strona zarządzania ajentami"""
    from flask import g, redirect, url_for
    if not g.get('user'):
        return redirect(url_for('auth.login'))
        
    # Use new SQLite database service for agents (Serena pattern)
    db_service = get_database_service()
    ajenci = db_service.get_ajenci()
    
    # Use system_memory for locations (same as /lokale page)
    memory = get_system_memory()
    lokale = memory.get_lokale()
    
    return render_template('manage/ajenci_new_ui.html', ajenci=ajenci, lokale=lokale)

@ajenci_bp.route('/ajenci/<string:agent_name>')
def agent_dashboard(agent_name):
    """Dashboard indywidualnego ajenta - /ajenci/imie_nazwisko"""
    from flask import g
    if not g.get('user'):
        return jsonify({'error': 'Brak autoryzacji'}), 401
    
    try:
        # Convert URL name to search pattern (imie_nazwisko -> Imie Nazwisko)
        name_parts = agent_name.replace('_', ' ').title().split()
        
        # Find agent by name - use same source as /ajenci page (database)
        db_service = get_database_service()
        ajenci = db_service.get_ajenci()
        
        agent = None
        for ajent in ajenci:
            first_name = ajent.get('firstName', '').strip()
            last_name = ajent.get('lastName', '').strip()
            
            if len(name_parts) >= 2:
                if first_name.lower() == name_parts[0].lower() and last_name.lower() == name_parts[1].lower():
                    agent = ajent
                    break
        
        if not agent:
            flash(f'Nie znaleziono ajenta: {agent_name.replace("_", " ")}', 'error')
            return redirect(url_for('ajenci.ajenci_page'))
        
        # Get business units for this agent
        business_units = agent.get('businessUnits', [])
        
        # Get revenue data for each business unit (last 3 periods)
        try:
            from services.revenue_service import get_revenue_service
            revenue_service = get_revenue_service()
        except Exception as revenue_error:
            logger.warning(f"Revenue service not available: {revenue_error}")
            revenue_service = None
        
        # Enrich business units with revenue data (CONTEXT7: multiple billing scenarios)
        total_agent_revenue = 0
        revenue_breakdown = []  # For displaying sub-units
        
        for unit in business_units:
            csv_id = unit.get('csvId', '')
            if csv_id and revenue_service:
                try:
                    # TODO: Get real revenue data from database when available
                    # For now use mock data based on CSV IDs
                    unit['recent_revenue'] = [0, 0, 0]  # Will be filled from real data
                    
                    # Mock data for testing (remove when real revenue service works)
                    if csv_id == '11':  # Katarzyna Starosta podmiot 1
                        unit['recent_revenue'] = [1200, 1100, 1000]
                        unit['mock_current_revenue'] = 1200
                    elif csv_id == '30':  # Katarzyna Starosta podmiot 2  
                        unit['recent_revenue'] = [800, 750, 700]
                        unit['mock_current_revenue'] = 800
                    elif csv_id == '19':  # Pęczyński
                        unit['recent_revenue'] = [4590, 0, 0]
                        unit['mock_current_revenue'] = 4590
                    elif csv_id == '28':  # Kosek-Giłka  
                        unit['recent_revenue'] = [4550, 0, 0]
                        unit['mock_current_revenue'] = 4550
                    elif csv_id == '20':  # Wrotyńska
                        unit['recent_revenue'] = [6350, 0, 0]
                        unit['mock_current_revenue'] = 6350
                    else:
                        unit['recent_revenue'] = [0, 0, 0]
                        unit['mock_current_revenue'] = 0
                        
                    unit['total_recent'] = sum(unit['recent_revenue'])
                    total_agent_revenue += unit.get('mock_current_revenue', 0)
                    
                    # Add to breakdown for display
                    if unit.get('mock_current_revenue', 0) > 0:
                        revenue_breakdown.append({
                            'unit_name': unit['name'],
                            'csv_id': csv_id,
                            'amount': unit['mock_current_revenue']
                        })
                    
                except Exception as e:
                    logger.warning(f"Error getting revenue for CSV {csv_id}: {e}")
                    unit['recent_revenue'] = [0, 0, 0]
                    unit['total_recent'] = 0
                    unit['mock_current_revenue'] = 0
            else:
                unit['recent_revenue'] = [0, 0, 0]
                unit['total_recent'] = 0
                unit['mock_current_revenue'] = 0
        
        # Add aggregated revenue data to agent
        agent['total_revenue_current'] = total_agent_revenue
        agent['revenue_breakdown'] = revenue_breakdown
        agent['billing_mode'] = agent.get('billingMode', 'separate')  # Default to separate billing
        
        # MOCK: Bilanse okresowe (na podstawie struktury z Excel Aleksandry Łozińskiej)
        # TODO: To będzie zastąpione przez real kalkulacje z revenue_service + cost_service
        mock_balances = []
        
        if agent['firstName'] == 'Katarzyna' and agent['lastName'] == 'Starosta':
            # Mock data dla testów - 2 podmioty, każdy generuje przychody
            mock_balances = [
                {
                    'period_code': '15.07.25-14.08.25',
                    'period_display': '15.07.25-14.08.25',
                    'period_balance': 1245.67,  # (1200+800)*0.52 - koszty
                    'cumulative_balance': 3891.34,  # Saldo narastające 
                    'revenue_gross': 1200 + 800,  # Z dwóch podmiotów
                    'revenue_agent_share': (1200 + 800) * 0.52,  # 52% dla ajenta
                    'costs': 794.33,  # Mockowe koszty
                    'invoice_required': True
                },
                {
                    'period_code': '15.06.25-14.07.25', 
                    'period_display': '15.06.25-14.07.25',
                    'period_balance': 957.44,  # Jak w Excel Aleksandry
                    'cumulative_balance': 2645.67,
                    'revenue_gross': 1900,
                    'revenue_agent_share': 1900 * 0.52,
                    'costs': 1030.56,
                    'invoice_required': True
                },
                {
                    'period_code': '15.05.25-14.06.25',
                    'period_display': '15.05.25-14.06.25', 
                    'period_balance': 1688.23,
                    'cumulative_balance': 1688.23,
                    'revenue_gross': 2200,
                    'revenue_agent_share': 2200 * 0.52,
                    'costs': 455.77,
                    'invoice_required': False  # Już rozliczony
                }
            ]
        else:
            # Inne agenci - placeholder
            mock_balances = []
            
        agent['period_balances'] = mock_balances
        
        # Get locations for reference
        memory = get_system_memory()
        lokale = memory.get_lokale()
        
        return render_template('ajenci/dashboard.html', 
                             agent=agent,
                             business_units=business_units,
                             lokale=lokale,
                             agent_url_name=agent_name)
                             
    except Exception as e:
        logger.error(f"❌ Agent dashboard error: {e}")
        flash(f'Błąd ładowania dashboard ajenta: {str(e)}', 'error')
        return redirect(url_for('ajenci.ajenci_page'))

# === API ENDPOINTS ===

@ajenci_bp.route('/api/ajenci', methods=['GET'])
def get_ajenci():
    """Pobiera listę ajentów"""
    try:
        from flask import g, session
        logger.info(f"🔐 GET agents: g.user={g.get('user')}, session_user_id={session.get('user_id')}")
        if not g.get('user'):
            logger.warning(f"❌ GET agents: No user in g - authorization failed")
            return jsonify({'error': 'Brak autoryzacji'}), 401
        
        # Check if force reload is requested
        force_reload = request.args.get('force_reload', 'false').lower() == 'true'
        
        # Use new SQLite database service (Serena pattern) 
        db_service = get_database_service()
        ajenci = db_service.get_ajenci(force_reload=force_reload)
        return jsonify({'success': True, 'ajenci': ajenci})
    except Exception as e:
        logger.error(f"❌ Get ajenci error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@ajenci_bp.route('/api/ajenci', methods=['POST']) 
def add_ajent():
    """Dodaje nowego ajenta i automatycznie tworzy konto użytkownika"""
    try:
        from flask import g
        from auth.auth_manager import AuthManager
        
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        memory = get_system_memory()
        
        # Validate required fields
        required_fields = ['firstName', 'lastName', 'email']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Pole {field} jest wymagane'}), 400
        
        # Validate email format
        email = data['email'].strip()
        if '@' not in email or '.' not in email:
            return jsonify({'error': 'Niepoprawny format email'}), 400
            
        # v1.46.14: Check if email already exists among ACTIVE users only
        # This allows reusing emails from soft-deleted agents
        auth_manager = AuthManager()
        existing_users = auth_manager._load_users()
        
        for existing_user in existing_users.values():
            if (existing_user.get('email', '').lower() == email.lower() and 
                existing_user.get('active', True)):  # Only check active users
                return jsonify({'error': f'Użytkownik z email {email} już istnieje'}), 400
        
        # First, try to add the agent
        agent_success = memory.add_ajent(data)
        
        if not agent_success:
            return jsonify({'error': 'Nie udało się dodać ajenta'}), 400
            
        # Get the newly created agent ID
        ajenci = memory.get_ajenci()
        new_agent = None
        for agent in ajenci:
            if (agent.get('firstName') == data['firstName'] and 
                agent.get('lastName') == data['lastName'] and 
                agent.get('email') == email):
                new_agent = agent
                break
        
        if not new_agent:
            return jsonify({'error': 'Błąd: Nie można znaleźć utworzonego ajenta'}), 500
            
        agent_id = new_agent.get('id')
        logger.info(f"🔍 Agent ID type: {type(agent_id)}, value: {agent_id}")
        
        # Generate username: firstname.lastname (lowercase)
        username = f"{data['firstName'].lower()}.{data['lastName'].lower()}"
        # Remove Polish characters and special chars
        username_clean = username.replace('ą', 'a').replace('ć', 'c').replace('ę', 'e')
        username_clean = username_clean.replace('ł', 'l').replace('ń', 'n').replace('ó', 'o')
        username_clean = username_clean.replace('ś', 's').replace('ź', 'z').replace('ż', 'z')
        username_clean = ''.join(c for c in username_clean if c.isalnum() or c == '.')
        
        # Check if username already exists, add number if needed
        base_username = username_clean
        counter = 1
        while username_clean in existing_users:
            username_clean = f"{base_username}{counter}"
            counter += 1
        
        # Generate random password
        password = auth_manager.generate_random_password(8)
        
        # Create user account (agent_id is already string)
        user_created = auth_manager.create_user(
            username=username_clean,
            email=email,
            password=password,
            first_name=data['firstName'],
            last_name=data['lastName'],
            role='agent',
            user_type='agent',
            agent_id=agent_id
        )
        
        if not user_created:
            # Rollback: remove the agent if user creation failed
            logger.error(f"Failed to create user for agent {agent_id}, rolling back...")
            memory.remove_ajent(agent_id)
            return jsonify({
                'error': 'Nie udało się utworzyć konta użytkownika. Agent nie został dodany.'
            }), 500
        
        # v1.46.12: Create business units if provided in the request
        business_units = data.get('businessUnits', [])
        created_units = []
        failed_units = []
        
        if business_units:
            db_service = get_database_service()
            logger.info(f"🏢 Processing {len(business_units)} business units for agent {agent_id}")
            
            for i, unit_data in enumerate(business_units):
                try:
                    import uuid
                    # Ensure the unit has an ID
                    if not unit_data.get('id'):
                        unit_data['id'] = str(uuid.uuid4())
                    
                    logger.info(f"🏢 Unit {i+1}: {unit_data}")
                    success, message = db_service.create_business_unit(agent_id, unit_data)
                    
                    if success:
                        created_units.append({
                            'name': unit_data.get('name'),
                            'csvId': unit_data.get('csvId')
                        })
                        logger.info(f"✅ Created business unit: {unit_data.get('name')} (CSV ID: {unit_data.get('csvId')})")
                    else:
                        failed_units.append({
                            'name': unit_data.get('name'),
                            'csvId': unit_data.get('csvId'),
                            'error': message
                        })
                        logger.warning(f"❌ Failed to create business unit {unit_data.get('name')}: {message}")
                        
                except Exception as unit_error:
                    failed_units.append({
                        'name': unit_data.get('name', 'Unknown'),
                        'csvId': unit_data.get('csvId', 'Unknown'),
                        'error': str(unit_error)
                    })
                    logger.error(f"❌ Exception creating business unit {unit_data.get('name')}: {unit_error}")
        
        # CRITICAL FIX: Force cache invalidation to ensure new agent appears immediately
        # The SystemDatabaseService has a 1-minute cache that prevents fresh data
        db_service = get_database_service()
        db_service.refs['cached_agents'] = None  # Clear cache
        db_service.refs['last_cache_time'] = None  # Reset cache time
        
        # Success - return response with generated password and business unit creation results
        # Prepare response message based on business unit creation results
        base_message = f'Dodano ajenta: {data["firstName"]} {data["lastName"]}'
        
        if business_units:
            if created_units and not failed_units:
                business_message = f'. Utworzono {len(created_units)} firm(y).'
            elif created_units and failed_units:
                business_message = f'. Utworzono {len(created_units)} firm(y), {len(failed_units)} nie udało się dodać.'
            elif failed_units and not created_units:
                business_message = f'. UWAGA: Nie udało się dodać żadnej firmy!'
            else:
                business_message = ''
        else:
            business_message = ''
        
        response_data = {
            'success': True, 
            'message': base_message + business_message,
            'agent_id': agent_id,
            'user_created': True,
            'login_credentials': {
                'username': username_clean,
                'password': password,
                'email': email
            },
            'instructions': {
                'pl': f'Konto użytkownika zostało utworzone. Login: {username_clean}, Hasło: {password}. Prosimy o zmianę hasła przy pierwszym logowaniu.',
                'en': f'User account created. Login: {username_clean}, Password: {password}. Please change password on first login.'
            }
        }
        
        # Add business unit results if any were processed
        if business_units:
            response_data['business_units'] = {
                'created': created_units,
                'failed': failed_units,
                'total_requested': len(business_units),
                'created_count': len(created_units),
                'failed_count': len(failed_units)
            }
            
            # If any business units failed to create, mark this as a partial success
            if failed_units:
                response_data['partial_success'] = True
                response_data['warnings'] = [f"Nie udało się utworzyć {len(failed_units)} firm(y)"]
        
        return jsonify(response_data)
            
    except Exception as e:
        logger.error(f"❌ Add ajent error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500


@ajenci_bp.route('/api/ajenci/<int:ajent_id>', methods=['PUT'])
def update_ajent(ajent_id):
    """Aktualizuje dane ajenta"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
        
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Brak danych'}), 400
        
        # Use new SQLite database service
        db_service = get_database_service()
        
        # Update agent data
        updated_agent = {
            'firstName': data.get('firstName', ''),
            'lastName': data.get('lastName', ''),
            'email': data.get('email', ''),
            'city': data.get('city', ''),
            'active': data.get('active', True),
            'billingMode': data.get('billingMode', 'separate'),
            'businessUnits': data.get('businessUnits', [])
        }
        
        success = db_service.update_agent(ajent_id, updated_agent)
        
        if success:
            logger.info(f"✅ Updated agent {ajent_id}: {updated_agent['firstName']} {updated_agent['lastName']}")
            return jsonify({
                'success': True,
                'message': f'Zaktualizowano ajenta: {updated_agent["firstName"]} {updated_agent["lastName"]}',
                'agent': updated_agent
            })
        else:
            return jsonify({'error': 'Nie znaleziono ajenta'}), 404
            
    except Exception as e:
        logger.error(f"❌ Update ajent error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@ajenci_bp.route('/api/ajenci/<int:ajent_id>', methods=['DELETE'])
def delete_ajent(ajent_id):
    """Usuwa ajenta (compatible with both schema versions)"""
    try:
        from flask import g, session
        logger.info(f"🔐 DELETE agent {ajent_id}: g.user={g.get('user')}, session_user_id={session.get('user_id')}")
        if not g.get('user'):
            logger.warning(f"❌ DELETE agent {ajent_id}: No user in g - authorization failed")
            return jsonify({'error': 'Brak autoryzacji'}), 401
        
        # Use same database service as GET endpoint for consistency
        db_service = get_database_service()
        
        try:
            conn = db_service.get_connection()
            cursor = conn.cursor()
            
            # First, check if agent exists (handle both schema versions)
            try:
                # Try with deleted_at column first (newer schema)
                cursor.execute("""
                    SELECT id, first_name, last_name FROM agents 
                    WHERE id = ? AND (deleted_at IS NULL OR deleted_at = '')
                """, (ajent_id,))
                agent = cursor.fetchone()
                has_deleted_at = True
            except Exception as e:
                if "no such column" in str(e) and "deleted_at" in str(e):
                    # Fallback for production schema without deleted_at
                    cursor.execute("""
                        SELECT id, first_name, last_name FROM agents 
                        WHERE id = ? AND active = 1
                    """, (ajent_id,))
                    agent = cursor.fetchone()
                    has_deleted_at = False
                else:
                    raise e
            
            if not agent:
                conn.close()
                return jsonify({'error': 'Ajent nie istnieje lub został już usunięty'}), 404
            
            # v1.46.12: CRITICAL FIX - Also soft delete associated business units to prevent orphaned records
            # This prevents CSV ID conflicts when creating new agents with same IDs (19/38)
            try:
                cursor.execute("""
                    UPDATE business_units 
                    SET deleted_at = CURRENT_TIMESTAMP 
                    WHERE agent_id = ? AND (deleted_at IS NULL OR deleted_at = '')
                """, (ajent_id,))
                
                deleted_units_count = cursor.rowcount
                logger.info(f"🧹 Soft deleted {deleted_units_count} business units for agent {ajent_id}")
            except Exception as bu_error:
                logger.warning(f"⚠️ Could not soft delete business units (table may not have deleted_at column): {bu_error}")
            
            # Perform delete based on schema capabilities
            if has_deleted_at:
                # Soft delete: set deleted_at timestamp (preferred method)
                cursor.execute("""
                    UPDATE agents 
                    SET deleted_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (ajent_id,))
                logger.info(f"✅ Soft deleted agent ID {ajent_id} using deleted_at column")
            else:
                # Fallback: Use active flag (for production schema)
                cursor.execute("""
                    UPDATE agents 
                    SET active = 0, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (ajent_id,))
                logger.info(f"✅ Deactivated agent ID {ajent_id} using active flag")
            
            conn.commit()
            conn.close()
            
            # v1.46.14: CRITICAL FIX - Also deactivate user account to allow email reuse
            try:
                from auth.auth_manager import AuthManager
                auth_manager = AuthManager()
                
                # Find user by agent_id
                users = auth_manager._load_users()
                user_to_deactivate = None
                
                for user_id, user_data in users.items():
                    if str(user_data.get('agent_id', '')) == str(ajent_id):
                        user_to_deactivate = user_id
                        break
                
                if user_to_deactivate:
                    users[user_to_deactivate]['active'] = False
                    
                    # Save back to file
                    import json
                    with open(auth_manager.db_path, 'w') as f:
                        json.dump(users, f, indent=2)
                    
                    logger.info(f"🔐 Deactivated user account for agent {ajent_id}: {user_to_deactivate}")
                else:
                    logger.warning(f"⚠️ No user account found for agent {ajent_id}")
                    
            except Exception as user_error:
                logger.warning(f"⚠️ Could not deactivate user account for agent {ajent_id}: {user_error}")
            
            # Clear cache to force reload
            db_service.refs['cached_agents'] = None
            db_service.refs['last_cache_time'] = None
            
            logger.info(f"✅ Successfully deleted agent ID {ajent_id}: {agent['first_name']} {agent['last_name']}")
            
            return jsonify({
                'success': True, 
                'message': f'Usunięto ajenta: {agent["first_name"]} {agent["last_name"]}'
            })
            
        except Exception as e:
            if 'conn' in locals():
                conn.close()
            raise e
            
    except Exception as e:
        logger.error(f"❌ Delete ajent error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@ajenci_bp.route('/api/ajenci/<int:ajent_id>/lokale', methods=['POST'])
def assign_lokal_to_ajent(ajent_id):
    """Przypisuje lokal do ajenta"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        lokal_name = data.get('lokal_name', '').strip()
        
        if not lokal_name:
            return jsonify({'error': 'Nazwa lokalu nie może być pusta'}), 400
            
        memory = get_system_memory()
        
        # Check if location exists in system
        available_lokale = memory.get_lokale()
        if lokal_name not in available_lokale:
            return jsonify({'error': 'Lokal nie istnieje w systemie'}), 400
        
        # Get agent
        ajent = memory.get_ajent(ajent_id)
        if not ajent:
            return jsonify({'error': 'Ajent nie istnieje'}), 404
        
        # Check if location is already assigned
        current_lokale = ajent.get('lokale', [])
        if lokal_name in current_lokale:
            return jsonify({'error': 'Lokal jest już przypisany do tego ajenta'}), 400
        
        # Add location to agent
        current_lokale.append(lokal_name)
        ajent['lokale'] = current_lokale
        
        success = memory.update_ajent(ajent_id, ajent)
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Przypisano lokal: {lokal_name}',
                'ajent': memory.get_ajent(ajent_id)
            })
        else:
            return jsonify({'error': 'Nie udało się przypisać lokalu'}), 500
            
    except Exception as e:
        logger.error(f"❌ Assign lokal error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@ajenci_bp.route('/api/ajenci/<int:ajent_id>/lokale', methods=['DELETE'])
def remove_lokal_from_ajent(ajent_id):
    """Usuwa lokal od ajenta"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        lokal_name = data.get('lokal_name', '').strip()
        
        if not lokal_name:
            return jsonify({'error': 'Nazwa lokalu nie może być pusta'}), 400
            
        memory = get_system_memory()
        
        # Get agent
        ajent = memory.get_ajent(ajent_id)
        if not ajent:
            return jsonify({'error': 'Ajent nie istnieje'}), 404
        
        # Remove location from agent
        current_lokale = ajent.get('lokale', [])
        if lokal_name not in current_lokale:
            return jsonify({'error': 'Lokal nie jest przypisany do tego ajenta'}), 400
        
        current_lokale.remove(lokal_name)
        ajent['lokale'] = current_lokale
        
        success = memory.update_ajent(ajent_id, ajent)
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Usunięto lokal: {lokal_name}',
                'ajent': memory.get_ajent(ajent_id)
            })
        else:
            return jsonify({'error': 'Nie udało się usunąć lokalu'}), 500
            
    except Exception as e:
        logger.error(f"❌ Remove lokal error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

# USUNIĘTY DUPLIKAT ENDPOINTA /api/lokale 
# Był konflikt routingu - ten endpoint zwracał tylko 'nazwa' bez sale_aktywne
# Poprawny endpoint jest w lokale_bp.get_lokale_api() który zwraca pełne dane

def _validate_location_capacity(location_name, requested_rooms):
    """Waliduje czy business unit nie ma więcej sal niż lokalizacja"""
    try:
        import sqlite3
        conn = sqlite3.connect('data/fakturnik.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Znajdź lokalizację po nazwie
        cursor.execute("""
            SELECT sale_male + sale_duze as total_rooms 
            FROM locations 
            WHERE nazwa = ? AND deleted_at IS NULL
        """, (location_name,))
        
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return False, f"Lokalizacja '{location_name}' nie istnieje"
        
        available_rooms = result['total_rooms']
        
        if requested_rooms > available_rooms:
            return False, f"Business unit nie może mieć {requested_rooms} sal - lokalizacja '{location_name}' ma tylko {available_rooms} sal"
        
        return True, None
        
    except Exception as e:
        logger.error(f"❌ Error validating location capacity: {e}")
        return False, f"Błąd walidacji lokalizacji: {str(e)}"

@ajenci_bp.route('/api/ajenci/<int:ajent_id>/business-units', methods=['POST'])
def add_business_unit_to_ajent(ajent_id):
    """Dodaje jednostkę biznesową do ajenta"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        
        # Validate required fields (NIP is optional as per user request)
        required_fields = ['name', 'csvId']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Pole {field} jest wymagane'}), 400
        
        # Walidacja lokalizacji i liczby sal
        if data.get('lokal') and data.get('roomCount'):
            room_count = float(data.get('roomCount', 0))
            if room_count > 0:
                is_valid, error_msg = _validate_location_capacity(data['lokal'], room_count)
                if not is_valid:
                    return jsonify({'error': error_msg}), 400
        
        import uuid
        
        # Generate new ID for business unit
        business_unit = {
            'id': str(uuid.uuid4()),
            'name': data['name'].strip(),
            'nip': data.get('nip', '').strip(),
            'csvId': data['csvId'].strip(),
            'lokal': data.get('lokal'),
            'roomCount': data.get('roomCount'),
            'ulica': data.get('ulica', '').strip(),
            'kod_pocztowy': data.get('kod_pocztowy', '').strip(),
            'miasto': data.get('miasto', '').strip()
        }
        
        # Use SQLite database service to create business unit
        db_service = get_database_service()
        success, message = db_service.create_business_unit(ajent_id, business_unit)
        
        if success:
            # Get updated agent data from SQLite
            agents = db_service.get_ajenci()
            updated_agent = next((a for a in agents if a['id'] == ajent_id), None)
            
            return jsonify({
                'success': True, 
                'message': message,
                'ajent': updated_agent
            })
        else:
            return jsonify({'error': message}), 500
            
    except Exception as e:
        logger.error(f"❌ Add business unit error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@ajenci_bp.route('/api/ajenci/<int:ajent_id>/business-units/<business_unit_id>', methods=['GET'])
def get_business_unit_for_ajent(ajent_id, business_unit_id):
    """Pobiera szczegóły jednostki biznesowej ajenta"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        # Use SQLite database service to get business unit details
        db_service = get_database_service()
        
        try:
            conn = db_service.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, name, nip, csv_id, location_name, room_count, 
                       ulica, kod_pocztowy, miasto, created_at, updated_at
                FROM business_units 
                WHERE id = ? AND agent_id = ?
            """, (business_unit_id, ajent_id))
            
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                return jsonify({'error': 'Nie znaleziono jednostki biznesowej'}), 404
            
            business_unit = {
                'id': row['id'],
                'name': row['name'],
                'nip': row['nip'] or '',
                'csv_id': row['csv_id'],
                'location_name': row['location_name'] or '',
                'room_count': float(row['room_count'] or 0),
                'ulica': row['ulica'] or '',
                'kod_pocztowy': row['kod_pocztowy'] or '',
                'miasto': row['miasto'] or '',
                'created_at': row['created_at'],
                'updated_at': row['updated_at']
            }
            
            return jsonify({
                'success': True,
                'business_unit': business_unit
            })
            
        except Exception as e:
            logger.error(f"❌ Database error getting business unit {business_unit_id}: {e}")
            return jsonify({'error': f'Błąd bazy danych: {str(e)}'}), 500
            
    except Exception as e:
        logger.error(f"❌ Get business unit error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@ajenci_bp.route('/api/ajenci/<int:ajent_id>/business-units/<business_unit_id>', methods=['PUT'])
def update_business_unit_for_ajent(ajent_id, business_unit_id):
    """Aktualizuje jednostkę biznesową ajenta"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        
        # Validate required fields (NIP is optional as per user request)
        required_fields = ['name', 'csvId']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Pole {field} jest wymagane'}), 400
        
        # Walidacja lokalizacji i liczby sal
        if data.get('lokal') and data.get('roomCount'):
            room_count = float(data.get('roomCount', 0))
            if room_count > 0:
                is_valid, error_msg = _validate_location_capacity(data['lokal'], room_count)
                if not is_valid:
                    return jsonify({'error': error_msg}), 400
        
        # Use SQLite database service (consistent with get_ajenci)
        db_service = get_database_service()
        
        # Update business unit directly in SQLite with all fields
        success = db_service.update_business_unit(business_unit_id, {
            'name': data['name'].strip(),
            'nip': data['nip'].strip(),
            'csv_id': data['csvId'].strip(),
            'location_name': data.get('lokal', ''),
            'room_count': data.get('roomCount', 0),
            'ulica': data.get('ulica', ''),
            'kod_pocztowy': data.get('kodPocztowy', ''),
            'miasto': data.get('miasto', '')
        })
        
        if not success:
            return jsonify({'error': 'Nie znaleziono business unit lub błąd aktualizacji'}), 404
        
        # Return success - data updated in SQLite
        return jsonify({
            'success': True, 
            'message': f'Zaktualizowano firmę: {data["name"]}',
            'business_unit': {
                'id': business_unit_id,
                'name': data['name'],
                'nip': data['nip'],
                'csvId': data['csvId'],
                'lokal': data.get('lokal', ''),
                'roomCount': data.get('roomCount', 0)
            }
        })
            
    except Exception as e:
        logger.error(f"❌ Update business unit error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@ajenci_bp.route('/api/ajenci/<int:ajent_id>/business-units/<business_unit_id>', methods=['DELETE'])
def remove_business_unit_from_ajent(ajent_id, business_unit_id):
    """Usuwa jednostkę biznesową od ajenta"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
        
        memory = get_system_memory()
        
        # Get agent
        ajent = memory.get_ajent(ajent_id)
        if not ajent:
            return jsonify({'error': 'Ajent nie istnieje'}), 404
        
        # Check if business units exist
        if 'businessUnits' not in ajent:
            return jsonify({'error': 'Ajent nie ma przypisanych firm'}), 400
        
        # Find and remove business unit
        business_units = ajent['businessUnits']
        unit_to_remove = None
        for unit in business_units:
            if unit.get('id') == business_unit_id:
                unit_to_remove = unit
                break
        
        if not unit_to_remove:
            return jsonify({'error': 'Firma nie jest przypisana do tego ajenta'}), 400
        
        business_units.remove(unit_to_remove)
        ajent['businessUnits'] = business_units
        
        success = memory.update_ajent(ajent_id, ajent)
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Usunięto firmę: {unit_to_remove["name"]}',
                'ajent': memory.get_ajent(ajent_id)
            })
        else:
            return jsonify({'error': 'Nie udało się usunąć firmy'}), 500
            
    except Exception as e:
        logger.error(f"❌ Remove business unit error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@ajenci_bp.route('/api/ajenci/clear-test-data', methods=['POST'])
def clear_test_data():
    """Clear test revenue data and optionally test agents"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        clear_agents = data.get('clear_agents', False)
        
        results = {'cleared': []}
        
        # Clear revenue entries
        import os
        import shutil
        
        if os.path.exists('./revenue_entries.json'):
            os.remove('./revenue_entries.json')
            results['cleared'].append('revenue_entries.json')
        
        if os.path.exists('./monthly_balances.json'):
            os.remove('./monthly_balances.json')
            results['cleared'].append('monthly_balances.json')
        
        if os.path.exists('./agent_invoices.json'):
            os.remove('./agent_invoices.json')
            results['cleared'].append('agent_invoices.json')
        
        # Clear generated invoices folder
        if os.path.exists('./generated_invoices'):
            shutil.rmtree('./generated_invoices')
            os.makedirs('./generated_invoices')
            results['cleared'].append('generated_invoices/')
        
        # Optionally clear test agents (keep only real ones)
        if clear_agents:
            memory = get_system_memory()
            ajenci = memory.get_ajenci()
            
            # Remove test agents (those with "Test" in name or obviously fake data)
            real_ajenci = []
            removed_count = 0
            
            for ajent in ajenci:
                first_name = ajent.get('firstName', '')
                last_name = ajent.get('lastName', '')
                email = ajent.get('email', '')
                
                # Keep agents that look real (avoid "Test" names, fake emails)
                if ('test' not in first_name.lower() and 
                    'test' not in last_name.lower() and 
                    'test' not in email.lower() and
                    '@artyz.pl' in email):
                    real_ajenci.append(ajent)
                else:
                    removed_count += 1
            
            # Update memory with real agents only
            memory.memory['ajenci'] = real_ajenci
            memory.save_memory()
            
            results['cleared'].append(f'{removed_count} testowych ajentów')
        
        logger.info(f"🧹 Cleared test data: {results['cleared']}")
        
        return jsonify({
            'success': True,
            'message': f'Wyczyszczono dane testowe: {", ".join(results["cleared"])}',
            'cleared': results['cleared']
        })
        
    except Exception as e:
        logger.error(f"❌ Clear test data error: {e}")
        return jsonify({'error': str(e)}), 500

@ajenci_bp.route('/api/ajenci/<int:agent_id>/debug-costs/<period>', methods=['GET'])
def debug_agent_costs(agent_id, period):
    """Debug endpoint for testing database-based cost calculation"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        logger.info(f"🐛 Debug costs for agent {agent_id}, period {period}")
        
        # Test new database cost service
        costs_result = database_cost_service.get_agent_costs_for_period(agent_id, period)
        
        # Get agent info for debugging
        memory = get_system_memory()
        agent = memory.get_ajent(agent_id)
        
        # Parse period for database queries
        from services.database_cost_service import DatabaseCostService
        temp_service = DatabaseCostService()
        start_date, end_date = temp_service._parse_period(period)
        
        # Get raw database data for comparison
        import sqlite3
        conn = sqlite3.connect('./data/fakturnik.db')
        conn.row_factory = sqlite3.Row
        
        # Get all invoices in period for agent categories
        agent_categories = ['Czynsz franczyza', 'Media', 'Bilansowe', 'Prowizje']
        placeholders = ','.join(['?' for _ in agent_categories])
        
        query = f"""
            SELECT kategoria, lokal, kwota_netto, kontrahent, data_wystawienia
            FROM faktury 
            WHERE deleted_at IS NULL 
            AND data_wystawienia >= ? AND data_wystawienia <= ?
            AND kategoria IN ({placeholders})
            ORDER BY lokal, kategoria
        """
        
        cursor = conn.execute(query, [start_date, end_date] + agent_categories)
        raw_invoices = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        debug_data = {
            'agent_info': {
                'id': agent_id,
                'name': f"{agent['firstName']} {agent['lastName']}" if agent else 'Unknown',
                'business_units': agent.get('businessUnits', []) if agent else []
            },
            'period_info': {
                'original': period,
                'parsed_start': start_date,
                'parsed_end': end_date
            },
            'cost_calculation_result': costs_result,
            'raw_database_invoices': {
                'total_found': len(raw_invoices),
                'by_category': {},
                'by_location': {},
                'sample_invoices': raw_invoices[:10]
            },
            'debug_timestamp': datetime.now().isoformat()
        }
        
        # Group raw invoices by category and location
        for inv in raw_invoices:
            cat = inv['kategoria']
            loc = inv['lokal'] or 'Unknown'
            
            if cat not in debug_data['raw_database_invoices']['by_category']:
                debug_data['raw_database_invoices']['by_category'][cat] = {'count': 0, 'total': 0.0}
            
            if loc not in debug_data['raw_database_invoices']['by_location']:
                debug_data['raw_database_invoices']['by_location'][loc] = {'count': 0, 'total': 0.0}
            
            amount = float(inv['kwota_netto'] or 0)
            debug_data['raw_database_invoices']['by_category'][cat]['count'] += 1
            debug_data['raw_database_invoices']['by_category'][cat]['total'] += amount
            debug_data['raw_database_invoices']['by_location'][loc]['count'] += 1
            debug_data['raw_database_invoices']['by_location'][loc]['total'] += amount
        
        return jsonify(debug_data)
        
    except Exception as e:
        logger.error(f"❌ Debug costs error: {e}")
        return jsonify({'error': str(e)}), 500

@ajenci_bp.route('/api/ajenci/<int:agent_id>/bilanse/generate', methods=['POST'])
def generate_agent_balance(agent_id):
    """
    Generate/recalculate balances for specific agent
    Called by manual recalculation button in agent dashboard
    """
    if not g.get('user'):
        return jsonify({'error': 'Brak autoryzacji'}), 401
    
    try:
        logger.info(f"🧮 Manual balance recalculation requested for agent {agent_id}")
        
        # Get request parameters
        data = request.get_json() or {}
        force_recalculate = data.get('force_recalculate', True)
        clear_cache = data.get('clear_cache', True)
        
        # Get billing service
        billing_service = get_billing_service_v2()
        
        # Clear cache if requested
        if clear_cache:
            logger.info(f"🗑️ Clearing cache for agent {agent_id}")
            billing_service.clear_cache()
        
        # Get available periods for this agent
        available_periods = billing_service.get_available_periods()
        if not available_periods:
            return jsonify({
                'success': False,
                'error': 'Brak dostępnych okresów do przeliczenia'
            })
        
        # Get agent info
        agents_data = billing_service.get_all_agents_with_business_units()
        if agent_id not in agents_data:
            return jsonify({
                'success': False,
                'error': f'Agent {agent_id} nie został znaleziony'
            })
        
        agent = agents_data[agent_id]
        if not agent['active']:
            return jsonify({
                'success': False,
                'error': f'Agent {agent["full_name"]} nie jest aktywny'
            })
        
        if not agent['business_units']:
            return jsonify({
                'success': False,
                'error': f'Agent {agent["full_name"]} nie ma podmiotów biznesowych'
            })
        
        logger.info(f"💰 Recalculating balances for agent {agent['full_name']} ({len(available_periods)} periods)")
        
        # Calculate balances for all available periods
        success_count = 0
        error_count = 0
        results = []
        
        for period in available_periods:
            try:
                balance_result = billing_service.calculate_agent_balance(
                    agent_id, 
                    period, 
                    force_recalculate=force_recalculate
                )
                
                if 'error' in balance_result:
                    logger.warning(f"⚠️ Error calculating balance for period {period}: {balance_result['error']}")
                    error_count += 1
                else:
                    success_count += 1
                    results.append({
                        'period': period,
                        'balance': balance_result['total_balance'],
                        'revenue': balance_result['total_revenue'],
                        'costs': balance_result['total_costs']
                    })
            except Exception as e:
                logger.error(f"❌ Error calculating balance for period {period}: {e}")
                error_count += 1
        
        # Log results
        logger.info(f"✅ Balance recalculation complete: {success_count} success, {error_count} errors")
        
        return jsonify({
            'success': True,
            'message': f'Przeliczono bilanse dla ajenta {agent["full_name"]}',
            'agent_id': agent_id,
            'agent_name': agent['full_name'],
            'periods_count': success_count,
            'periods_with_errors': error_count,
            'total_periods': len(available_periods),
            'results_summary': {
                'total_balance': sum(r['balance'] for r in results),
                'total_revenue': sum(r['revenue'] for r in results),
                'total_costs': sum(r['costs'] for r in results),
                'periods': results
            },
            'recalculation_date': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Error generating balance for agent {agent_id}: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
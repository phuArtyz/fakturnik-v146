#!/usr/bin/env python3
# 🏢 Locations Blueprint - Zarządzanie lokalami
# Fakturnik v2.0 - Database-driven location management

import logging
import sqlite3
from datetime import datetime
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, g
from flask import current_app
from services.system_memory import get_system_memory

# Create blueprint
lokale_bp = Blueprint('lokale', __name__)

logger = logging.getLogger(__name__)

# Access auth manager from Flask app
def get_auth_manager():
    return current_app.auth_manager

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect('data/fakturnik.db')
    conn.row_factory = sqlite3.Row
    return conn

@lokale_bp.route('/lokale')
def lokale_page():
    """Main locations page with table view"""
    auth = get_auth_manager()
    
    # Check permissions
    if not g.get('user'):
        return redirect("/auth/login")
    
    # Get user role for permission checks
    user_role = g.user.get('role')
    
    # Agents only see dashboard, not location management
    if user_role == 'agent':
        flash('Brak uprawnień do zarządzania lokalami.', 'warning')
        return redirect(url_for('main.dashboard'))
    
    # Get filter parameters
    miasto = request.args.get('miasto')
    status = request.args.get('status', 'aktywny')
    search = request.args.get('search')
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Build query with filters - simplified for current database structure
        query = """
            SELECT 
                l.*,
                0 as agent_count,
                0 as total_assigned_rooms
            FROM locations l
            WHERE l.deleted_at IS NULL
        """
        params = []
        
        if miasto:
            query += " AND l.miasto = ?"
            params.append(miasto)
        
        if status:
            query += " AND l.status = ?"
            params.append(status)
            
        if search:
            query += " AND (l.nazwa LIKE ? OR l.ulica LIKE ? OR l.miasto LIKE ?)"
            search_term = f"%{search}%"
            params.extend([search_term, search_term, search_term])
        
        query += " GROUP BY l.id ORDER BY l.miasto, l.nazwa"
        
        cursor.execute(query, params)
        locations = cursor.fetchall()
        
        # Get statistics - adapted for current database structure
        stats_query = """
            SELECT 
                COUNT(DISTINCT id) as total_locations,
                SUM(sale_razem) as total_rooms,
                0 as total_deposits,
                COUNT(DISTINCT CASE WHEN status = 'aktywny' THEN id END) as active_count,
                COUNT(DISTINCT miasto) as city_count
            FROM locations
            WHERE deleted_at IS NULL AND is_centrala = 0
        """
        cursor.execute(stats_query)
        stats = cursor.fetchone()
        
        # Get cities for filter
        cursor.execute("SELECT DISTINCT miasto FROM locations WHERE deleted_at IS NULL ORDER BY miasto")
        cities = [row['miasto'] for row in cursor.fetchall()]
        
        conn.close()
        
        # Convert rows to dicts for easier template access
        locations_list = []
        for loc in locations:
            loc_dict = dict(loc)
            # Calculate room utilization
            if loc_dict['sale_razem'] and loc_dict['total_assigned_rooms']:
                loc_dict['utilization'] = round((loc_dict['total_assigned_rooms'] / loc_dict['sale_razem']) * 100, 1)
            else:
                loc_dict['utilization'] = 0
            locations_list.append(loc_dict)
        
        return render_template('manage/lokale_new_ui_complete.html',
                             locations=locations_list,
                             stats=dict(stats) if stats else {},
                             cities=cities,
                             current_miasto=miasto,
                             current_status=status,
                             search_query=search,
                             user_role=user_role)
                             
    except Exception as e:
        logger.error(f"Error loading locations: {e}")
        flash('Błąd podczas ładowania lokali.', 'danger')
        return redirect(url_for('main.dashboard'))

@lokale_bp.route('/api/lokale/<int:location_id>')
def get_location_details(location_id):
    """Get detailed information about a location"""
    auth = get_auth_manager()
    
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get location details
        cursor.execute("""
            SELECT * FROM locations 
            WHERE id = ? AND deleted_at IS NULL
        """, (location_id,))
        location = cursor.fetchone()
        
        if not location:
            return jsonify({'error': 'Location not found'}), 404
        
        location_dict = dict(location)
        
        # Get assigned agents (if not viewer role)
        if g.user.get('role') != 'viewer':
            cursor.execute("""
                SELECT 
                    al.*,
                    aj.firstName || ' ' || aj.lastName as agent_name,
                    aj.email as agent_email
                FROM locations al
                JOIN (
                    SELECT id, firstName, lastName, email 
                    FROM json_each(
                        (SELECT readfile('system_memory.json'))
                    ) 
                    WHERE json_extract(value, '$.ajenci') IS NOT NULL
                ) aj ON al.agent_id = aj.id
                WHERE al.location_id = ?
            """, (location_id,))
            
            # For now, get agent assignments from locations table
            cursor.execute("""
                SELECT * FROM locations 
                WHERE location_id = ?
            """, (location_id,))
            agents = [dict(row) for row in cursor.fetchall()]
            location_dict['assigned_agents'] = agents
        
        conn.close()
        
        # Financial fields not available in current database structure
        # Hide financial data for non-admin users
        # if g.user.get('role') not in ['admin']:
        #     financial_fields = ['czynsz_miesieczny', 'kaucja', 'oplaty_dodatkowe', 
        #                       'data_umowy', 'data_konca_umowy']
        #     for field in financial_fields:
        #         if field in location_dict:
        #             location_dict[field] = None
        
        return jsonify({'success': True, 'location': location_dict})
        
    except Exception as e:
        logger.error(f"Error getting location details: {e}")
        return jsonify({'error': str(e)}), 500

# Database endpoint removed - using system_memory endpoint instead

@lokale_bp.route('/api/lokale/<int:location_id>', methods=['PUT'])
def update_location(location_id):
    """Update location (admin/manager only)"""
    auth = get_auth_manager()
    
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    if g.user.get('role') not in ['admin', 'manager']:
        return jsonify({'error': 'Insufficient permissions'}), 403
    
    try:
        data = request.json
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Build update query based on role
        update_fields = []
        params = []
        
        # Basic fields (manager can update) - limited to existing columns
        basic_fields = ['nazwa', 'ulica', 'miasto', 'kod_pocztowy', 
                       'sale_male', 'sale_duze', 'sale_razem',
                       'powierzchnia_m2', 'notatki', 'status']
        
        for field in basic_fields:
            if field in data:
                update_fields.append(f"{field} = ?")
                params.append(data[field])
        
        # Financial fields (admin only) - disabled for current database structure
        # if g.user.get('role') == 'admin':
        #     financial_fields = ['czynsz_miesieczny', 'kaucja', 
        #                       'oplaty_dodatkowe', 'data_umowy', 
        #                       'data_konca_umowy']
        #     for field in financial_fields:
        #         if field in data:
        #             update_fields.append(f"{field} = ?")
        #             params.append(data[field])
        
        # Add audit fields
        update_fields.append("updated_by = ?")
        params.append(g.user.get('username'))
        
        # Add location_id at the end
        params.append(location_id)
        
        # Execute update
        query = f"""
            UPDATE locations 
            SET {', '.join(update_fields)}
            WHERE id = ? AND deleted_at IS NULL
        """
        
        cursor.execute(query, params)
        
        if cursor.rowcount == 0:
            conn.close()
            return jsonify({'error': 'Location not found'}), 404
        
        conn.commit()
        conn.close()
        
        logger.info(f"Updated location ID {location_id}")
        return jsonify({'success': True})
        
    except Exception as e:
        logger.error(f"Error updating location: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_bp.route('/api/lokale/<int:location_id>', methods=['DELETE'])
def delete_location(location_id):
    """Soft delete location (admin only)"""
    auth = get_auth_manager()
    
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    if g.user.get('role') != 'admin':
        return jsonify({'error': 'Only administrators can delete locations'}), 403
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Soft delete
        cursor.execute("""
            UPDATE locations 
            SET deleted_at = CURRENT_TIMESTAMP,
                deleted_by = ?
            WHERE id = ? AND deleted_at IS NULL
        """, (g.user.get('username'), location_id))
        
        if cursor.rowcount == 0:
            conn.close()
            return jsonify({'error': 'Location not found'}), 404
        
        conn.commit()
        conn.close()
        
        logger.info(f"Soft deleted location ID {location_id}")
        return jsonify({'success': True})
        
    except Exception as e:
        logger.error(f"Error deleting location: {e}")
        return jsonify({'error': str(e)}), 500

# Export locations list for invoice assignment
@lokale_bp.route('/api/lokale/list')
def get_locations_list():
    """Get simple list of locations for dropdowns"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, nazwa, miasto, sale_razem
            FROM locations 
            WHERE deleted_at IS NULL AND status = 'aktywny'
            ORDER BY miasto, nazwa
        """)
        
        locations = []
        for row in cursor.fetchall():
            locations.append({
                'id': row['id'],
                'nazwa': row['nazwa'],
                'miasto': row['miasto'],
                'sale': row['sale_razem'],
                'display': f"{row['nazwa']} ({row['sale_razem']} sal)"
            })
        
        conn.close()
        return jsonify({'success': True, 'locations': locations})
        
    except Exception as e:
        logger.error(f"Error getting locations list: {e}")
        return jsonify({'error': str(e)}), 500

# Agent-Location assignment management
@lokale_bp.route('/api/lokale/<int:location_id>/agents', methods=['GET', 'POST', 'DELETE'])
def manage_location_agents(location_id):
    """Manage agent assignments for a location"""
    auth = get_auth_manager()
    
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    if g.user.get('role') not in ['admin', 'manager']:
        return jsonify({'error': 'Insufficient permissions'}), 403
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if request.method == 'GET':
            # Get current assignments for this location
            cursor.execute("""
                SELECT 
                    al.*,
                    l.nazwa as location_name
                FROM locations al
                JOIN locations l ON al.location_id = l.id
                WHERE al.location_id = ?
                ORDER BY al.is_primary DESC, al.przydzielone_sale DESC
            """, (location_id,))
            
            assignments = []
            for row in cursor.fetchall():
                assignment = dict(row)
                # Get agent details from system_memory
                from services.system_memory import get_system_memory
                memory = get_system_memory()
                ajenci = memory.get_ajenci()
                
                # Find agent by ID
                agent_info = None
                for ajent in ajenci:
                    if ajent.get('id') == assignment['agent_id']:
                        agent_info = ajent
                        break
                
                if agent_info:
                    assignment['agent_name'] = f"{agent_info.get('firstName', '')} {agent_info.get('lastName', '')}".strip()
                    assignment['agent_city'] = agent_info.get('city', '')
                    assignment['agent_unit'] = agent_info.get('businessUnit', '')
                else:
                    assignment['agent_name'] = f"Agent ID: {assignment['agent_id']}"
                    assignment['agent_city'] = ''
                    assignment['agent_unit'] = ''
                
                assignments.append(assignment)
            
            conn.close()
            return jsonify({'success': True, 'assignments': assignments})
            
        elif request.method == 'POST':
            # Add new agent assignment
            data = request.json
            agent_id = data.get('agent_id')
            przydzielone_sale = float(data.get('przydzielone_sale', 1.0))
            is_primary = bool(data.get('is_primary', False))
            notatki = data.get('notatki', '')
            
            if not agent_id:
                return jsonify({'error': 'Agent ID is required'}), 400
                
            # Check if assignment already exists
            cursor.execute("""
                SELECT id FROM locations 
                WHERE agent_id = ? AND location_id = ?
            """, (agent_id, location_id))
            
            if cursor.fetchone():
                return jsonify({'error': 'Agent już jest przypisany do tego lokalu'}), 400
            
            # If setting as primary, remove primary flag from other assignments
            if is_primary:
                cursor.execute("""
                    UPDATE locations 
                    SET is_primary = 0 
                    WHERE location_id = ?
                """, (location_id,))
            
            # Insert new assignment
            cursor.execute("""
                INSERT INTO locations 
                (agent_id, location_id, przydzielone_sale, is_primary, notatki, created_by)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (agent_id, location_id, przydzielone_sale, is_primary, notatki, g.user.get('username')))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Assigned agent {agent_id} to location {location_id} with {przydzielone_sale} rooms")
            return jsonify({'success': True, 'message': 'Agent został przypisany do lokalu'})
            
        elif request.method == 'DELETE':
            # Remove agent assignment
            data = request.json
            assignment_id = data.get('assignment_id')
            
            if not assignment_id:
                return jsonify({'error': 'Assignment ID is required'}), 400
            
            cursor.execute("""
                DELETE FROM locations 
                WHERE id = ? AND location_id = ?
            """, (assignment_id, location_id))
            
            if cursor.rowcount == 0:
                conn.close()
                return jsonify({'error': 'Assignment not found'}), 404
            
            conn.commit()
            conn.close()
            
            logger.info(f"Removed assignment {assignment_id} from location {location_id}")
            return jsonify({'success': True, 'message': 'Przypisanie zostało usunięte'})
            
    except Exception as e:
        logger.error(f"Error managing location agents: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_bp.route('/api/agents/list')
def get_agents_list():
    """Get list of all agents for assignment dropdowns"""
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        from services.system_memory import get_system_memory
        memory = get_system_memory()
        ajenci = memory.get_ajenci()
        
        agents = []
        for ajent in ajenci:
            agent_id = ajent.get('id')
            if agent_id:
                name = f"{ajent.get('firstName', '')} {ajent.get('lastName', '')}".strip()
                city = ajent.get('city', '')
                unit = ajent.get('businessUnit', '')
                
                agents.append({
                    'id': agent_id,
                    'name': name,
                    'city': city,
                    'unit': unit,
                    'display': f"{name} ({city})" if city else name
                })
        
        # Sort by name
        agents.sort(key=lambda x: x['name'])
        
        return jsonify({'success': True, 'agents': agents})
        
    except Exception as e:
        logger.error(f"Error getting agents list: {e}")
        return jsonify({'error': str(e)}), 500

# === API ENDPOINTS FOR NEW LOCATION MANAGER ===

@lokale_bp.route('/api/lokale', methods=['GET'])
def get_lokale_api():
    """API endpoint to get locations from system memory"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
        
        memory = get_system_memory()
        lokale_raw = memory.get_lokale()
        
        # Debug: Check what we get from memory
        print(f"🔍 DEBUG: Got {len(lokale_raw)} locations from memory")
        if len(lokale_raw) > 1:
            print(f"🔍 DEBUG: Second location type: {type(lokale_raw[1])}")
            if hasattr(lokale_raw[1], '__dict__'):
                print(f"🔍 DEBUG: Second location __dict__: {lokale_raw[1].__dict__}")
            else:
                print(f"🔍 DEBUG: Second location dir: {[attr for attr in dir(lokale_raw[1]) if not attr.startswith('_')]}")
        
        # Convert Lokal objects to dictionaries for JSON serialization
        lokale = []
        for lokal in lokale_raw:
            if hasattr(lokal, 'nazwa'):
                # Convert object to dictionary with all attributes
                if hasattr(lokal, '__dict__'):
                    lokal_dict = dict(lokal.__dict__)
                else:
                    # Fallback to dir() method for objects without __dict__
                    lokal_dict = {}
                    for attr in dir(lokal):
                        if not attr.startswith('_'):
                            try:
                                value = getattr(lokal, attr)
                                if not callable(value):
                                    lokal_dict[attr] = value
                            except:
                                continue
                lokale.append(lokal_dict)
            elif isinstance(lokal, dict):
                lokale.append(lokal)
            else:
                lokale.append({'nazwa': str(lokal)})
        return jsonify({'success': True, 'lokale': lokale})
    except Exception as e:
        logger.error(f"❌ Get lokale error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@lokale_bp.route('/api/lokale', methods=['POST'])
def add_lokal_api():
    """API endpoint to add new location"""
    try:
        logger.info(f"🔍 DEBUG: add_lokal_api called")
        logger.info(f"🔍 DEBUG: g object: {g}")
        logger.info(f"🔍 DEBUG: g.get('user'): {g.get('user', 'NO_USER')}")
        
        if not g.get('user'):
            logger.warning("❌ No user in g context")
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        
        # Validate required fields  
        logger.info(f"🔍 DEBUG: data received: {data}")
        if not data.get('nazwa') or not data.get('sale'):
            logger.warning(f"❌ Missing required fields: nazwa={data.get('nazwa')}, sale={data.get('sale')}")
            return jsonify({'error': 'Nazwa i liczba sal są wymagane'}), 400
            
        memory = get_system_memory()
        logger.info(f"✅ DEBUG: Got system memory")
        
        # Check if location already exists
        existing_lokale = memory.get_lokale()
        logger.info(f"✅ DEBUG: Got {len(existing_lokale)} existing lokale")
        if any(getattr(lok, 'nazwa', None) == data['nazwa'] for lok in existing_lokale):
            return jsonify({'error': f'Lokal {data["nazwa"]} już istnieje'}), 400
        
        # Create location object
        new_lokal = {
            'nazwa': data['nazwa'].strip(),
            'sale': float(data['sale']),
            'notatki': data.get('notatki', '').strip(),
            'equipment': data.get('equipment', []),
            'created_date': datetime.now().isoformat(),
            'updated_date': datetime.now().isoformat()
        }
        
        # Add to memory
        success = memory.add_lokal(new_lokal)
        
        if success:
            logger.info(f"✅ Added location: {new_lokal['nazwa']} ({new_lokal['sale']} sal)")
            return jsonify({
                'success': True,
                'message': f'Dodano lokal: {new_lokal["nazwa"]}',
                'lokal': new_lokal
            })
        else:
            return jsonify({'error': 'Nie udało się dodać lokalu'}), 500
            
    except Exception as e:
        logger.error(f"❌ Add lokal API error: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_bp.route('/api/lokale/memory/<location_name>', methods=['PUT'])
def update_lokal_api(location_name):
    """API endpoint to update location in system memory"""
    try:
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        memory = get_system_memory()
        
        # Get current locations
        lokale = memory.get_lokale()
        
        # Find location to update
        location_found = False
        for i, lokal in enumerate(lokale):
            if hasattr(lokal, 'nazwa'):
                current_name = lokal.nazwa
            elif isinstance(lokal, dict):
                current_name = lokal.get('nazwa')
            else:
                continue
                
            if current_name == location_name:
                location_found = True
                
                # Update location data
                if isinstance(lokal, dict):
                    # Update dict directly
                    lokal.update(data)
                else:
                    # Update object attributes
                    for key, value in data.items():
                        setattr(lokal, key, value)
                
                # Update in memory system
                lokale[i] = lokal
                logger.info(f"✅ Updated location: {location_name}")
                break
        
        if not location_found:
            return jsonify({'error': f'Lokal "{location_name}" nie został znaleziony'}), 404
        
        # Convert locations to dictionaries for JSON serialization
        lokale_dict = []
        for lokal in lokale:
            if hasattr(lokal, '__dict__'):
                lokale_dict.append(dict(lokal.__dict__))
            elif isinstance(lokal, dict):
                lokale_dict.append(lokal)
            else:
                # Fallback for string locations
                lokale_dict.append(str(lokal))
        
        # Save updated locations back to memory  
        success = memory.update_lokale(lokale_dict)
        
        if success:
            logger.info(f"✅ Successfully updated location: {location_name}")
            return jsonify({
                'success': True,
                'message': f'Zaktualizowano lokal: {location_name}',
                'location': data
            })
        else:
            return jsonify({'error': 'Nie udało się zapisać zmian w pamięci systemu'}), 500
            
    except Exception as e:
        logger.error(f"❌ Update lokal API error: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_bp.route('/api/lokale/memory/<location_name>', methods=['DELETE'])
def delete_lokal_api(location_name):
    """API endpoint to delete location"""
    try:
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        memory = get_system_memory()
        
        # Delete logic would go here
        # For now, return not implemented
        return jsonify({'error': 'Funkcja usuwania w trakcie implementacji'}), 501
            
    except Exception as e:
        logger.error(f"❌ Delete lokal API error: {e}")
        return jsonify({'error': str(e)}), 500
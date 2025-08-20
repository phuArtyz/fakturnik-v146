#!/usr/bin/env python3
"""
CLEAN LOCATIONS SYSTEM - Simple and working
Uses locations_new table with proper city/street structure
"""

import logging
import sqlite3
from datetime import datetime
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, g
from flask import current_app

# Create blueprint
lokale_clean_bp = Blueprint('lokale_clean', __name__)

logger = logging.getLogger(__name__)

def get_auth_manager():
    return current_app.auth_manager

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect('data/fakturnik.db')
    conn.row_factory = sqlite3.Row
    return conn

@lokale_clean_bp.route('/lokale')
def lokale_page():
    """Main locations page"""
    if not g.get('user'):
        return redirect("/auth/login")
    
    user_role = g.user.get('role')
    
    # Agents only see dashboard, not location management
    if user_role == 'agent':
        flash('Brak uprawnień do zarządzania lokalami.', 'warning')
        return redirect(url_for('main.dashboard'))
    
    return render_template('lokale_fixed.html', user_role=user_role)

@lokale_clean_bp.route('/lokale-fixed')
def lokale_fixed_page():
    """Fixed locations page - proper design"""
    if not g.get('user'):
        return redirect("/auth/login")
    
    user_role = g.user.get('role')
    
    # Agents only see dashboard, not location management
    if user_role == 'agent':
        flash('Brak uprawnień do zarządzania lokalami.', 'warning')
        return redirect(url_for('main.dashboard'))
    
    return render_template('lokale_fixed.html', user_role=user_role)

@lokale_clean_bp.route('/api/locations/clean', methods=['GET'])
def get_locations():
    """Get all locations"""
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT l.id, l.nazwa as name, l.miasto as city, l.ulica as street, 
                   (COALESCE(l.sale_duze, 0) + COALESCE(l.sale_male, 0)) as total_rooms, 
                   COALESCE(l.sale_duze, 0) as large_rooms, 
                   COALESCE(l.sale_male, 0) as small_rooms, 
                   CASE WHEN l.status = 'aktywny' THEN 1 ELSE 0 END as active, 
                   l.notatki as notes, l.status,
                   l.data_otwarcia as opening_date, l.created_at, l.updated_at, l.created_by, l.updated_by
            FROM locations l
            WHERE l.deleted_at IS NULL
            ORDER BY 
                CASE WHEN l.status = 'aktywny' THEN 1 ELSE 2 END,
                l.miasto, l.ulica
        """)
        
        locations = []
        for row in cursor.fetchall():
            locations.append({
                'id': row['id'],
                'name': row['name'],
                'city': row['city'],
                'street': row['street'],
                'total_rooms': int(row['total_rooms']),
                'large_rooms': int(row['large_rooms']) if row['large_rooms'] else 0,
                'small_rooms': int(row['small_rooms']) if row['small_rooms'] else 0,
                'active': bool(row['active']),
                'status': row['status'],
                'notes': row['notes'] or '',
                'opening_date': row['opening_date'],
                'created_at': row['created_at'],
                'updated_at': row['updated_at'],
                'created_by': row['created_by'],
                'updated_by': row['updated_by'],
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'locations': locations,
            'count': len(locations)
        })
        
    except Exception as e:
        logger.error(f"Error getting locations: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_clean_bp.route('/api/locations/clean', methods=['POST'])
def add_location():
    """Add new location"""
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    if g.user.get('role') not in ['admin', 'manager']:
        return jsonify({'error': 'Insufficient permissions'}), 403
    
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data.get('name') or not data.get('city') or not data.get('street'):
            return jsonify({'error': 'Nazwa, miasto i ulica są wymagane'}), 400
        
        if not data.get('total_rooms'):
            return jsonify({'error': 'Liczba sal jest wymagana'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if location already exists
        cursor.execute("SELECT id FROM locations WHERE nazwa = ? AND deleted_at IS NULL", (data['name'],))
        if cursor.fetchone():
            return jsonify({'error': f"Lokal '{data['name']}' już istnieje"}), 400
        
        # Insert new location
        cursor.execute("""
            INSERT INTO locations (nazwa, miasto, ulica, sale_duze, sale_male, notatki, created_by, updated_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data['name'].strip(),
            data['city'].strip(),
            data['street'].strip(),
            int(data.get('large_rooms', 1)),
            int(data.get('small_rooms', 1)),
            data.get('notes', '').strip(),
            g.user.get('username', 'system'),
            g.user.get('username', 'system')
        ))
        
        location_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info(f"✅ Added location: {data['name']} ({data['total_rooms']} rooms)")
        return jsonify({
            'success': True,
            'message': f"Dodano lokal: {data['name']}",
            'location_id': location_id
        })
        
    except Exception as e:
        logger.error(f"Error adding location: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_clean_bp.route('/api/locations/clean/<int:location_id>', methods=['GET'])
def get_location_details(location_id):
    """Get location details"""
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, nazwa as name, miasto as city, ulica as street, 
                   (COALESCE(sale_duze, 0) + COALESCE(sale_male, 0)) as total_rooms, 
                   COALESCE(sale_duze, 0) as large_rooms, 
                   COALESCE(sale_male, 0) as small_rooms, 
                   CASE WHEN status = 'aktywny' THEN 1 ELSE 0 END as active,
                   notatki as notes,
                   data_otwarcia as opening_date, created_at, updated_at, created_by, updated_by
            FROM locations 
            WHERE id = ? AND deleted_at IS NULL
        """, (location_id,))
        
        row = cursor.fetchone()
        if not row:
            return jsonify({'error': 'Location not found'}), 404
        
        location = {
            'id': row['id'],
            'name': row['name'],
            'city': row['city'],
            'street': row['street'],
            'total_rooms': int(row['total_rooms']),
            'large_rooms': int(row['large_rooms']) if row['large_rooms'] else 0,
            'small_rooms': int(row['small_rooms']) if row['small_rooms'] else 0,
            'active': bool(row['active']),
            'notes': row['notes'] or '',
            'opening_date': row['opening_date'],
            'created_at': row['created_at'],
            'updated_at': row['updated_at'],
            'created_by': row['created_by'],
            'updated_by': row['updated_by']
        }
        
        conn.close()
        
        return jsonify({
            'success': True,
            'location': location
        })
        
    except Exception as e:
        logger.error(f"Error getting location details: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_clean_bp.route('/api/locations/clean/<int:location_id>', methods=['PUT'])
def update_location(location_id):
    """Update location"""
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    if g.user.get('role') not in ['admin', 'manager']:
        return jsonify({'error': 'Insufficient permissions'}), 403
    
    try:
        data = request.get_json()
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if location exists
        cursor.execute("SELECT id FROM locations WHERE id = ? AND deleted_at IS NULL", (location_id,))
        if not cursor.fetchone():
            return jsonify({'error': 'Location not found'}), 404
        
        # Build update query
        update_fields = []
        params = []
        
        if 'name' in data:
            update_fields.append("nazwa = ?")
            params.append(data['name'].strip())
        
        if 'city' in data:
            update_fields.append("miasto = ?")
            params.append(data['city'].strip())
        
        if 'street' in data:
            update_fields.append("ulica = ?")
            params.append(data['street'].strip())
        
        if 'total_rooms' in data:
            # Update both duze and male sale (split evenly if not specified)
            large = data.get('large_rooms', int(data['total_rooms']) // 2)
            small = data.get('small_rooms', int(data['total_rooms']) - large)
            update_fields.append("sale_duze = ?")
            update_fields.append("sale_male = ?")
            params.append(large)
            params.append(small)
        
        if 'large_rooms' in data:
            update_fields.append("sale_duze = ?")
            params.append(int(data['large_rooms']))
        
        if 'small_rooms' in data:
            update_fields.append("sale_male = ?")
            params.append(int(data['small_rooms']))
        
        if 'opening_date' in data:
            update_fields.append("data_otwarcia = ?")
            params.append(data['opening_date'] if data['opening_date'] else None)
        
        if 'notes' in data:
            update_fields.append("notatki = ?")
            params.append(data['notes'].strip())
        
        if 'active' in data:
            update_fields.append("status = ?")
            params.append('aktywny' if data['active'] else 'nieaktywny')
        
        # Add audit fields
        update_fields.append("updated_at = CURRENT_TIMESTAMP")
        update_fields.append("updated_by = ?")
        params.append(g.user.get('username', 'system'))
        
        # Add location_id at the end
        params.append(location_id)
        
        # Execute update
        query = f"""
            UPDATE locations 
            SET {', '.join(update_fields)}
            WHERE id = ? AND deleted_at IS NULL
        """
        
        cursor.execute(query, params)
        conn.commit()
        conn.close()
        
        logger.info(f"✅ Updated location ID {location_id}")
        return jsonify({'success': True, 'message': 'Lokal został zaktualizowany'})
        
    except Exception as e:
        logger.error(f"Error updating location: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_clean_bp.route('/api/locations/clean/<int:location_id>', methods=['DELETE'])
def delete_location(location_id):
    """Delete location"""
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    if g.user.get('role') != 'admin':
        return jsonify({'error': 'Only administrators can delete locations'}), 403
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get location name for logging
        cursor.execute("SELECT nazwa as name FROM locations WHERE id = ? AND deleted_at IS NULL", (location_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({'error': 'Location not found'}), 404
        
        location_name = row['name']
        
        # For now, just deactivate instead of hard delete
        cursor.execute("""
            UPDATE locations 
            SET status = 'zamkniety', updated_at = CURRENT_TIMESTAMP, updated_by = ?
            WHERE id = ? AND deleted_at IS NULL
        """, (g.user.get('username', 'system'), location_id))
        
        conn.commit()
        conn.close()
        
        logger.info(f"✅ Deactivated location: {location_name} (ID: {location_id})")
        return jsonify({
            'success': True, 
            'message': f"Lokal '{location_name}' został dezaktywowany"
        })
        
    except Exception as e:
        logger.error(f"Error deleting location: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_clean_bp.route('/lokale/<int:location_id>')
def location_dashboard(location_id):
    """Individual location dashboard - /lokale/1"""
    if not g.get('user'):
        return redirect("/auth/login")
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get location details
        cursor.execute("""
            SELECT id, nazwa as name, miasto as city, ulica as street, 
                   (COALESCE(sale_duze, 0) + COALESCE(sale_male, 0)) as total_rooms, 
                   COALESCE(sale_duze, 0) as large_rooms, 
                   COALESCE(sale_male, 0) as small_rooms, 
                   CASE WHEN status = 'aktywny' THEN 1 ELSE 0 END as active,
                   notatki as notes,
                   data_otwarcia as opening_date, created_at, updated_at, created_by, updated_by
            FROM locations 
            WHERE id = ? AND deleted_at IS NULL
        """, (location_id,))
        
        row = cursor.fetchone()
        if not row:
            flash(f'Nie znaleziono lokalu o ID: {location_id}', 'error')
            return redirect(url_for('lokale_clean.lokale_page'))
        
        location = {
            'id': row['id'],
            'name': row['name'],
            'city': row['city'],
            'street': row['street'],
            'total_rooms': int(row['total_rooms']),
            'large_rooms': int(row['large_rooms']) if row['large_rooms'] else 0,
            'small_rooms': int(row['small_rooms']) if row['small_rooms'] else 0,
            'active': bool(row['active']),
            'notes': row['notes'] or '',
            'opening_date': row['opening_date'],
            'created_at': row['created_at'],
            'updated_at': row['updated_at'],
            'created_by': row['created_by'],
            'updated_by': row['updated_by']
        }
        
        # Room distribution now comes directly from database (large_rooms, small_rooms columns)
        
        conn.close()
        
        return render_template('lokale/dashboard.html', 
                             location=location)
                             
    except Exception as e:
        logger.error(f"❌ Location dashboard error: {e}")
        flash(f'Błąd ładowania dashboard lokalu: {str(e)}', 'error')
        return redirect(url_for('lokale_clean.lokale_page'))

@lokale_clean_bp.route('/lokale/<string:location_name>')
def location_dashboard_by_name(location_name):
    """Individual location dashboard by name - /lokale/warszawa_bacha_2"""
    if not g.get('user'):
        return redirect("/auth/login")
    
    try:
        # Convert URL name to search pattern (warszawa_bacha_2 -> Warszawa, Bacha 2)
        name_parts = location_name.replace('_', ' ').title().split()
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Try to find location by reconstructed name or parts
        search_name = ' '.join(name_parts)
        
        cursor.execute("""
            SELECT id, nazwa as name, miasto as city, ulica as street, 
                   (sale_duze + sale_male) as total_rooms, 
                   CASE WHEN status = 'aktywny' THEN 1 ELSE 0 END as active, notatki as notes,
                   created_at, updated_at, created_by, updated_by
            FROM locations 
            WHERE LOWER(REPLACE(nazwa, ' ', '_')) = LOWER(?)
               OR LOWER(REPLACE(miasto || '_' || ulica, ' ', '_')) = LOWER(?)
            ORDER BY (CASE WHEN status = 'aktywny' THEN 1 ELSE 0 END) DESC
            LIMIT 1
        """, (location_name, location_name))
        
        row = cursor.fetchone()
        if not row:
            flash(f'Nie znaleziono lokalu: {location_name.replace("_", " ")}', 'error')
            return redirect(url_for('lokale_clean.lokale_page'))
        
        # Redirect to ID-based URL for consistency
        return redirect(url_for('lokale_clean.location_dashboard', location_id=row['id']))
        
    except Exception as e:
        logger.error(f"❌ Location dashboard by name error: {e}")
        flash(f'Błąd ładowania dashboard lokalu: {str(e)}', 'error')
        return redirect(url_for('lokale_clean.lokale_page'))

@lokale_clean_bp.route('/api/locations/clean/for-dropdown')
def get_locations_for_dropdown():
    """Get locations list for dropdowns (miasto, ulica format)"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT miasto as city, ulica as street FROM locations 
            WHERE status = 'aktywny' 
            ORDER BY miasto, ulica
        """)
        
        # Format as "Miasto, Ulica" for dropdowns
        locations = [f"{row['city']}, {row['street']}" for row in cursor.fetchall()]
        conn.close()
        
        return jsonify({
            'success': True,
            'locations': locations
        })
        
    except Exception as e:
        logger.error(f"Error getting locations for dropdown: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_clean_bp.route('/api/agents-in-location')
def get_agents_in_location():
    """Get agents operating in specific location"""
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Expect location_id parameter instead of address for better performance
    location_id = request.args.get('location_id')
    address = request.args.get('address', '').strip()
    
    if not location_id and not address:
        return jsonify({'error': 'location_id or address parameter required'}), 400
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # If location_id provided, use fast foreign key join
        if location_id:
            cursor.execute("""
                SELECT DISTINCT 
                    a.id, a.first_name, a.last_name, a.email, a.active,
                    COUNT(bu.id) as business_units_count,
                    SUM(CASE WHEN bu.room_count IS NOT NULL THEN bu.room_count ELSE 0 END) as total_rooms
                FROM agents a
                JOIN business_units bu ON bu.agent_id = a.id
                WHERE bu.location_id = ? AND a.active = 1 AND bu.deleted_at IS NULL
                GROUP BY a.id, a.first_name, a.last_name, a.email, a.active
                ORDER BY a.last_name, a.first_name
            """, (location_id,))
        else:
            # Legacy fallback: lookup by address (slower)
            # First find location_id by address
            cursor.execute("""
                SELECT id FROM locations 
                WHERE (miasto LIKE ? OR ulica LIKE ?) AND deleted_at IS NULL
                LIMIT 1
            """, (f'%{address}%', f'%{address}%'))
            
            location_row = cursor.fetchone()
            if not location_row:
                return jsonify({'success': True, 'agents': [], 'location_address': address})
            
            location_id = location_row['id']
            
            # Now use foreign key join
            cursor.execute("""
                SELECT DISTINCT 
                    a.id, a.first_name, a.last_name, a.email, a.active,
                    COUNT(bu.id) as business_units_count,
                    SUM(CASE WHEN bu.room_count IS NOT NULL THEN bu.room_count ELSE 0 END) as total_rooms
                FROM agents a
                JOIN business_units bu ON bu.agent_id = a.id
                WHERE bu.location_id = ? AND a.active = 1 AND bu.deleted_at IS NULL
                GROUP BY a.id, a.first_name, a.last_name, a.email, a.active
                ORDER BY a.last_name, a.first_name
            """, (location_id,))
        
        agents = []
        for row in cursor.fetchall():
            # Get recent revenue for this agent (simplified)
            cursor.execute("""
                SELECT SUM(revenue) as total_revenue
                FROM revenue_monthly 
                WHERE agent_id = ? AND period >= date('now', '-3 months')
            """, (row['id'],))
            
            revenue_row = cursor.fetchone()
            total_revenue = revenue_row['total_revenue'] if revenue_row and revenue_row['total_revenue'] else 0
            
            agents.append({
                'id': row['id'],
                'firstName': row['first_name'],  # Correct column name
                'lastName': row['last_name'],    # Correct column name  
                'email': row['email'],
                'business_units_count': row['business_units_count'],
                'total_rooms': float(row['total_rooms']) if row['total_rooms'] else 0,
                'total_revenue': float(total_revenue) if total_revenue else 0
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'agents': agents,
            'location_address': address
        })
        
    except Exception as e:
        logger.error(f"Error getting agents in location: {e}")
        return jsonify({'error': str(e)}), 500
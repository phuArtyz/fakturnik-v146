#!/usr/bin/env python3
"""
NOWY SYSTEM LOKALI - OPARTY NA BAZIE DANYCH
Używa tabeli locations_enhanced + business_entities_service
"""

import logging
import sqlite3
from datetime import datetime
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, g
from flask import current_app

from services.business_entities_service import get_business_entities_service

# Create blueprint
lokale_new_bp = Blueprint('lokale_new', __name__)

logger = logging.getLogger(__name__)

def get_auth_manager():
    return current_app.auth_manager

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect('data/fakturnik.db')
    conn.row_factory = sqlite3.Row
    return conn

@lokale_new_bp.route('/lokale')
def lokale_page():
    """Main locations page with enhanced table view"""
    if not g.get('user'):
        return redirect("/auth/login")
    
    user_role = g.user.get('role')
    
    # Agents only see dashboard, not location management
    if user_role == 'agent':
        flash('Brak uprawnień do zarządzania lokalami.', 'warning')
        return redirect(url_for('main.dashboard'))
    
    return render_template('manage/lokale_enhanced.html', user_role=user_role)

@lokale_new_bp.route('/api/locations', methods=['GET'])
def get_locations():
    """Get all locations with availability data"""
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        entities_service = get_business_entities_service()
        locations = entities_service.get_all_locations_availability()
        
        return jsonify({
            'success': True,
            'locations': locations,
            'count': len(locations)
        })
        
    except Exception as e:
        logger.error(f"Error getting locations: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_new_bp.route('/api/locations/<int:location_id>', methods=['GET'])
def get_location_details(location_id):
    """Get detailed location information"""
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        entities_service = get_business_entities_service()
        
        # Get availability data
        availability = entities_service.get_location_availability(location_id)
        if 'error' in availability:
            return jsonify({'error': availability['error']}), 404
        
        # Get assigned entities
        entities = entities_service.get_location_entities(location_id, active_only=True)
        
        return jsonify({
            'success': True,
            'location': availability,
            'entities': entities
        })
        
    except Exception as e:
        logger.error(f"Error getting location details: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_new_bp.route('/api/locations', methods=['POST'])
def add_location():
    """Add new location"""
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    if g.user.get('role') not in ['admin', 'manager']:
        return jsonify({'error': 'Insufficient permissions'}), 403
    
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data.get('name') or not data.get('total_rooms'):
            return jsonify({'error': 'Nazwa i liczba sal są wymagane'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if location already exists
        cursor.execute("SELECT id FROM locations_enhanced WHERE name = ?", (data['name'],))
        if cursor.fetchone():
            return jsonify({'error': f"Lokal '{data['name']}' już istnieje"}), 400
        
        # Insert new location
        cursor.execute("""
            INSERT INTO locations_enhanced (name, city, total_rooms, active, notes, created_by)
            VALUES (?, ?, ?, 1, ?, ?)
        """, (
            data['name'].strip(),
            data.get('city', '').strip(),
            float(data['total_rooms']),
            data.get('notes', '').strip(),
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

@lokale_new_bp.route('/api/locations/<int:location_id>', methods=['PUT'])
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
        
        # Build update query
        update_fields = []
        params = []
        
        if 'name' in data:
            update_fields.append("name = ?")
            params.append(data['name'].strip())
        
        if 'city' in data:
            update_fields.append("city = ?")
            params.append(data['city'].strip())
        
        if 'total_rooms' in data:
            update_fields.append("total_rooms = ?")
            params.append(float(data['total_rooms']))
        
        if 'notes' in data:
            update_fields.append("notes = ?")
            params.append(data['notes'].strip())
        
        if 'active' in data:
            update_fields.append("active = ?")
            params.append(1 if data['active'] else 0)
        
        # Add audit fields
        update_fields.append("updated_at = CURRENT_TIMESTAMP")
        update_fields.append("updated_by = ?")
        params.append(g.user.get('username', 'system'))
        
        # Add location_id at the end
        params.append(location_id)
        
        # Execute update
        query = f"""
            UPDATE locations_enhanced 
            SET {', '.join(update_fields)}
            WHERE id = ?
        """
        
        cursor.execute(query, params)
        
        if cursor.rowcount == 0:
            conn.close()
            return jsonify({'error': 'Location not found'}), 404
        
        conn.commit()
        conn.close()
        
        logger.info(f"✅ Updated location ID {location_id}")
        return jsonify({'success': True, 'message': 'Lokal został zaktualizowany'})
        
    except Exception as e:
        logger.error(f"Error updating location: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_new_bp.route('/api/locations/<int:location_id>', methods=['DELETE'])
def delete_location(location_id):
    """Soft delete location (admin only)"""
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    if g.user.get('role') != 'admin':
        return jsonify({'error': 'Only administrators can delete locations'}), 403
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get location name for logging
        cursor.execute("SELECT name FROM locations_enhanced WHERE id = ?", (location_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({'error': 'Location not found'}), 404
        
        location_name = row['name']
        
        # Check if location has assignments
        cursor.execute("""
            SELECT COUNT(*) as count 
            FROM firm_location_assignments 
            WHERE location_id = ? AND end_date IS NULL
        """, (location_id,))
        
        assignments_count = cursor.fetchone()['count']
        
        if assignments_count > 0:
            # Soft delete - deactivate
            cursor.execute("""
                UPDATE locations_enhanced 
                SET active = 0, updated_at = CURRENT_TIMESTAMP, updated_by = ?
                WHERE id = ?
            """, (g.user.get('username', 'system'), location_id))
            message = f"Lokal '{location_name}' został dezaktywowany (ma aktywne przypisania)"
        else:
            # Hard delete - no assignments
            cursor.execute("DELETE FROM locations_enhanced WHERE id = ?", (location_id,))
            message = f"Lokal '{location_name}' został usunięty"
        
        conn.commit()
        conn.close()
        
        logger.info(f"✅ Deleted location: {location_name} (ID: {location_id})")
        return jsonify({'success': True, 'message': message})
        
    except Exception as e:
        logger.error(f"Error deleting location: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_new_bp.route('/api/locations/<int:location_id>/assign', methods=['POST'])
def assign_entity_to_location(location_id):
    """Assign business entity to location"""
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    if g.user.get('role') not in ['admin', 'manager']:
        return jsonify({'error': 'Insufficient permissions'}), 403
    
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data.get('business_entity_id') or not data.get('rooms_used'):
            return jsonify({'error': 'Business entity ID i liczba sal są wymagane'}), 400
        
        entities_service = get_business_entities_service()
        
        from services.business_entities_service import FirmLocationAssignment
        from datetime import datetime
        
        assignment = FirmLocationAssignment(
            business_entity_id=int(data['business_entity_id']),
            location_id=location_id,
            rooms_used=float(data['rooms_used']),
            start_date=data.get('start_date', datetime.now().strftime('%Y-%m-%d')),
            monthly_fixed_cost=float(data.get('monthly_fixed_cost', 0.0)),
            cost_sharing_notes=data.get('notes', '')
        )
        
        success, message, assignment_id = entities_service.assign_entity_to_location(assignment)
        
        if success:
            return jsonify({
                'success': True,
                'message': message,
                'assignment_id': assignment_id
            })
        else:
            return jsonify({'error': message}), 400
        
    except Exception as e:
        logger.error(f"Error assigning entity to location: {e}")
        return jsonify({'error': str(e)}), 500

@lokale_new_bp.route('/api/locations/summary')
def get_locations_summary():
    """Get locations summary statistics"""
    if not g.get('user'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        entities_service = get_business_entities_service()
        locations = entities_service.get_all_locations_availability()
        
        # Calculate summary statistics
        total_locations = len(locations)
        total_rooms = sum(loc['total_rooms'] for loc in locations)
        total_used = sum(loc['rooms_used'] for loc in locations)
        total_available = sum(loc['rooms_available'] for loc in locations)
        total_assignments = sum(loc['assignments_count'] for loc in locations)
        
        overall_utilization = (total_used / total_rooms * 100) if total_rooms > 0 else 0
        
        return jsonify({
            'success': True,
            'summary': {
                'total_locations': total_locations,
                'total_rooms': total_rooms,
                'total_used': total_used,
                'total_available': total_available,
                'total_assignments': total_assignments,
                'overall_utilization': round(overall_utilization, 1)
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting locations summary: {e}")
        return jsonify({'error': str(e)}), 500
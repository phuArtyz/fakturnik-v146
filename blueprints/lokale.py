#\!/usr/bin/env python3
# 🏢 Locations Blueprint - Zarządzanie lokalami
# Fakturnik v2.0 - Database-driven location management (simplified)

import logging
import sqlite3
from datetime import datetime
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, g
from flask import current_app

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
        return redirect(url_for('auth.login'))
    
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
        
        # Build query with filters (simplified - no agent_locations join)
        query = """
            SELECT * FROM locations 
            WHERE deleted_at IS NULL
        """
        params = []
        
        if miasto:
            query += " AND miasto = ?"
            params.append(miasto)
        
        if status:
            query += " AND status = ?"
            params.append(status)
            
        if search:
            query += " AND (nazwa LIKE ? OR ulica LIKE ? OR miasto LIKE ?)"
            search_term = f"%{search}%"
            params.extend([search_term, search_term, search_term])
        
        query += " ORDER BY miasto, nazwa"
        
        cursor.execute(query, params)
        locations = cursor.fetchall()
        
        # Get statistics (simplified)
        stats_query = """
            SELECT 
                COUNT(*) as total_locations,
                SUM(sale_razem) as total_rooms,
                COUNT(CASE WHEN status = 'aktywny' THEN 1 END) as active_count,
                COUNT(DISTINCT miasto) as city_count
            FROM locations
            WHERE deleted_at IS NULL AND is_centrala = 0
        """
        cursor.execute(stats_query)
        stats = cursor.fetchone()
        
        # Get cities for filter
        cursor.execute("SELECT DISTINCT miasto FROM locations WHERE deleted_at IS NULL AND miasto != '' ORDER BY miasto")
        cities = [row['miasto'] for row in cursor.fetchall()]
        
        conn.close()
        
        # Convert rows to dicts for easier template access
        locations_list = []
        for loc in locations:
            loc_dict = dict(loc)
            locations_list.append(loc_dict)
        
        logger.info(f"✅ Loaded {len(locations_list)} locations from database")
        
        return render_template('main/lokale.html',
                             lokale=locations_list,
                             stats=dict(stats) if stats else {},
                             cities=cities,
                             current_miasto=miasto,
                             current_status=status,
                             search_query=search,
                             user_role=user_role)
                             
    except Exception as e:
        logger.error(f"❌ Error loading locations: {e}")
        flash('Błąd podczas ładowania lokali.', 'danger')
        return redirect(url_for('main.dashboard'))

# API endpoints for AJAX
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
        logger.error(f"❌ Error getting locations list: {e}")
        return jsonify({'error': str(e)}), 500

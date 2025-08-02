#!/usr/bin/env python3
"""
Drive Links Management Blueprint
System do ręcznego dodawania linków Google Drive do faktur
"""

from flask import Blueprint, render_template, request, jsonify, session, g
import sqlite3
import logging
from datetime import datetime
import re

# Setup logging
logger = logging.getLogger(__name__)

# Create blueprint
drive_links_bp = Blueprint('drive_links', __name__, url_prefix='/drive-links')

def get_database_path():
    """Get database path"""
    return 'data/fakturnik.db'

def get_current_user():
    """Get current user info from session"""
    return {
        'user_id': session.get('user_id'),
        'username': session.get('username', 'Unknown'),
        'permissions': session.get('permissions', []),
        'full_name': session.get('full_name', session.get('username', 'Unknown'))
    }

def is_valid_drive_link(link):
    """Check if provided link is a valid Google Drive link"""
    if not link:
        return False
    
    # Google Drive link patterns
    patterns = [
        r'https://drive\.google\.com/file/d/([a-zA-Z0-9_-]+)',
        r'https://docs\.google\.com/spreadsheets/d/([a-zA-Z0-9_-]+)',
        r'https://drive\.google\.com/open\?id=([a-zA-Z0-9_-]+)'
    ]
    
    for pattern in patterns:
        if re.match(pattern, link.strip()):
            return True
    return False

@drive_links_bp.route('/')
def index():
    """Main page for managing drive links"""
    try:
        user = get_current_user()
        
        # Check permissions
        if 'manage_invoices' not in user['permissions'] and 'admin' not in user['permissions']:
            return render_template('error.html', 
                                message="Brak uprawnień do zarządzania linkami Google Drive"), 403
        
        # Get statistics
        conn = sqlite3.connect(get_database_path())
        cursor = conn.cursor()
        
        # Count totals
        cursor.execute('SELECT COUNT(*) FROM faktury WHERE deleted_at IS NULL')
        total_invoices = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM faktury WHERE deleted_at IS NULL AND (drive_link IS NULL OR drive_link = "")')
        missing_links = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM faktury WHERE deleted_at IS NULL AND drive_link IS NOT NULL AND drive_link != ""')
        has_links = cursor.fetchone()[0]
        
        conn.close()
        
        stats = {
            'total': total_invoices,
            'missing': missing_links,
            'has_links': has_links,
            'percentage_missing': round((missing_links / total_invoices * 100), 1) if total_invoices > 0 else 0
        }
        
        return render_template('drive_links.html', 
                             stats=stats, 
                             user=user)
        
    except Exception as e:
        logger.error(f"❌ Error in drive links index: {e}")
        return render_template('error.html', message=f"Błąd systemu: {e}"), 500

@drive_links_bp.route('/api/all-links')
def api_all_links():
    """API endpoint to get all invoices with their drive link status"""
    try:
        user = get_current_user()
        
        # Check permissions
        if 'manage_invoices' not in user['permissions'] and 'admin' not in user['permissions']:
            return jsonify({'error': 'Brak uprawnień'}), 403
        
        # Get pagination parameters
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        search = request.args.get('search', '').strip()
        filter_type = request.args.get('filter', 'all')  # all, missing, has_links
        
        offset = (page - 1) * per_page
        
        conn = sqlite3.connect(get_database_path())
        cursor = conn.cursor()
        
        # Build query based on filter
        base_query = "FROM faktury WHERE deleted_at IS NULL"
        
        if filter_type == 'missing':
            base_query += " AND (drive_link IS NULL OR drive_link = '')"
        elif filter_type == 'has_links':
            base_query += " AND drive_link IS NOT NULL AND drive_link != ''"
        
        if search:
            base_query += f""" AND (
                kontrahent LIKE '%{search}%' OR 
                numer_faktury LIKE '%{search}%' OR
                CAST(id AS TEXT) LIKE '%{search}%'
            )"""
        
        # Get total count
        cursor.execute(f"SELECT COUNT(*) {base_query}")
        total_count = cursor.fetchone()[0]
        
        # Get paginated results
        query = f"""
            SELECT id, lp, kontrahent, numer_faktury, kwota_brutto, 
                   data_wystawienia, typ, kategoria, lokal, created_at, drive_link
            {base_query}
            ORDER BY created_at DESC
            LIMIT {per_page} OFFSET {offset}
        """
        
        cursor.execute(query)
        invoices = []
        
        for row in cursor.fetchall():
            invoices.append({
                'id': row[0],
                'lp': row[1],
                'kontrahent': row[2],
                'numer_faktury': row[3],
                'kwota_brutto': float(row[4]) if row[4] else 0,
                'data_wystawienia': row[5],
                'typ': row[6],
                'kategoria': row[7],
                'lokal': row[8],
                'created_at': row[9],
                'drive_link': row[10],
                'has_link': bool(row[10] and row[10].strip())
            })
        
        conn.close()
        
        return jsonify({
            'invoices': invoices,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total_count,
                'pages': (total_count + per_page - 1) // per_page
            }
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting all links: {e}")
        return jsonify({'error': str(e)}), 500

@drive_links_bp.route('/api/missing-links')
def api_missing_links():
    """API endpoint to get invoices without drive links"""
    try:
        user = get_current_user()
        
        # Check permissions
        if 'manage_invoices' not in user['permissions'] and 'admin' not in user['permissions']:
            return jsonify({'error': 'Brak uprawnień'}), 403
        
        # Get pagination parameters
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        search = request.args.get('search', '').strip()
        
        offset = (page - 1) * per_page
        
        conn = sqlite3.connect(get_database_path())
        cursor = conn.cursor()
        
        # Build query with search
        base_query = """
            FROM faktury 
            WHERE deleted_at IS NULL 
            AND (drive_link IS NULL OR drive_link = "")
        """
        
        if search:
            base_query += f""" AND (
                kontrahent LIKE '%{search}%' OR 
                numer_faktury LIKE '%{search}%' OR
                CAST(id AS TEXT) LIKE '%{search}%'
            )"""
        
        # Get total count
        cursor.execute(f"SELECT COUNT(*) {base_query}")
        total_count = cursor.fetchone()[0]
        
        # Get paginated results
        query = f"""
            SELECT id, lp, kontrahent, numer_faktury, kwota_brutto, 
                   data_wystawienia, typ, kategoria, lokal, created_at
            {base_query}
            ORDER BY created_at DESC
            LIMIT {per_page} OFFSET {offset}
        """
        
        cursor.execute(query)
        invoices = []
        
        for row in cursor.fetchall():
            invoices.append({
                'id': row[0],
                'lp': row[1],
                'kontrahent': row[2],
                'numer_faktury': row[3],
                'kwota_brutto': float(row[4]) if row[4] else 0,
                'data_wystawienia': row[5],
                'typ': row[6],
                'kategoria': row[7],
                'lokal': row[8],
                'created_at': row[9]
            })
        
        conn.close()
        
        return jsonify({
            'invoices': invoices,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total_count,
                'pages': (total_count + per_page - 1) // per_page
            }
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting missing links: {e}")
        return jsonify({'error': str(e)}), 500

@drive_links_bp.route('/api/edit-link', methods=['POST'])
def api_edit_link():
    """API endpoint to edit existing Google Drive link"""
    try:
        user = get_current_user()
        
        # Check permissions
        if 'manage_invoices' not in user['permissions'] and 'admin' not in user['permissions']:
            return jsonify({'error': 'Brak uprawnień'}), 403
        
        data = request.get_json()
        invoice_id = data.get('invoice_id')
        drive_link = data.get('drive_link', '').strip()
        
        if not invoice_id:
            return jsonify({'error': 'Brak ID faktury'}), 400
        
        if not drive_link:
            return jsonify({'error': 'Brak linku Google Drive'}), 400
        
        # Validate drive link
        if not is_valid_drive_link(drive_link):
            return jsonify({'error': 'Niepoprawny format linku Google Drive'}), 400
        
        conn = sqlite3.connect(get_database_path())
        cursor = conn.cursor()
        
        # Check if invoice exists
        cursor.execute("""
            SELECT id, kontrahent, numer_faktury, drive_link 
            FROM faktury 
            WHERE id = ? AND deleted_at IS NULL
        """, (invoice_id,))
        
        invoice = cursor.fetchone()
        if not invoice:
            conn.close()
            return jsonify({'error': 'Faktura nie znaleziona'}), 404
        
        old_link = invoice[3]
        
        # Update drive link
        cursor.execute("""
            UPDATE faktury 
            SET drive_link = ?, 
                updated_at = ?,
                sheets_synced = 0
            WHERE id = ?
        """, (drive_link, datetime.now().isoformat(), invoice_id))
        
        conn.commit()
        conn.close()
        
        logger.info(f"✅ Updated drive link for invoice {invoice_id} by user {user['username']} - Old: {old_link[:50] if old_link else 'None'} → New: {drive_link[:50]}")
        
        return jsonify({
            'success': True,
            'message': f'Link Google Drive zaktualizowany dla faktury {invoice[2]}'
        })
        
    except Exception as e:
        logger.error(f"❌ Error editing drive link: {e}")
        return jsonify({'error': str(e)}), 500

@drive_links_bp.route('/api/add-link', methods=['POST'])
def api_add_link():
    """API endpoint to add Google Drive link to an invoice"""
    try:
        user = get_current_user()
        
        # Check permissions
        if 'manage_invoices' not in user['permissions'] and 'admin' not in user['permissions']:
            return jsonify({'error': 'Brak uprawnień'}), 403
        
        data = request.get_json()
        invoice_id = data.get('invoice_id')
        drive_link = data.get('drive_link', '').strip()
        
        if not invoice_id:
            return jsonify({'error': 'Brak ID faktury'}), 400
        
        if not drive_link:
            return jsonify({'error': 'Brak linku Google Drive'}), 400
        
        # Validate drive link
        if not is_valid_drive_link(drive_link):
            return jsonify({'error': 'Niepoprawny format linku Google Drive'}), 400
        
        conn = sqlite3.connect(get_database_path())
        cursor = conn.cursor()
        
        # Check if invoice exists and doesn't have drive link
        cursor.execute("""
            SELECT id, kontrahent, numer_faktury, drive_link 
            FROM faktury 
            WHERE id = ? AND deleted_at IS NULL
        """, (invoice_id,))
        
        invoice = cursor.fetchone()
        if not invoice:
            conn.close()
            return jsonify({'error': 'Faktura nie znaleziona'}), 404
        
        # Check if already has link
        if invoice[3] and invoice[3].strip():
            conn.close()
            return jsonify({'error': 'Faktura już ma link Google Drive'}), 400
        
        # Update drive link
        cursor.execute("""
            UPDATE faktury 
            SET drive_link = ?, 
                updated_at = ?,
                sheets_synced = 0
            WHERE id = ?
        """, (drive_link, datetime.now().isoformat(), invoice_id))
        
        conn.commit()
        conn.close()
        
        logger.info(f"✅ Added drive link for invoice {invoice_id} by user {user['username']}")
        
        return jsonify({
            'success': True,
            'message': f'Link Google Drive dodany do faktury {invoice[2]}'
        })
        
    except Exception as e:
        logger.error(f"❌ Error adding drive link: {e}")
        return jsonify({'error': str(e)}), 500

@drive_links_bp.route('/api/bulk-add-links', methods=['POST'])
def api_bulk_add_links():
    """API endpoint to add multiple drive links at once"""
    try:
        user = get_current_user()
        
        # Check permissions
        if 'manage_invoices' not in user['permissions'] and 'admin' not in user['permissions']:
            return jsonify({'error': 'Brak uprawnień'}), 403
        
        data = request.get_json()
        links_data = data.get('links', [])
        
        if not links_data:
            return jsonify({'error': 'Brak danych do przetworzenia'}), 400
        
        conn = sqlite3.connect(get_database_path())
        cursor = conn.cursor()
        
        success_count = 0
        error_count = 0
        errors = []
        
        for link_item in links_data:
            invoice_id = link_item.get('invoice_id')
            drive_link = link_item.get('drive_link', '').strip()
            
            try:
                if not invoice_id or not drive_link:
                    errors.append(f"ID {invoice_id}: Brak danych")
                    error_count += 1
                    continue
                
                if not is_valid_drive_link(drive_link):
                    errors.append(f"ID {invoice_id}: Niepoprawny link")
                    error_count += 1
                    continue
                
                # Check if invoice exists
                cursor.execute("""
                    SELECT kontrahent, drive_link 
                    FROM faktury 
                    WHERE id = ? AND deleted_at IS NULL
                """, (invoice_id,))
                
                invoice = cursor.fetchone()
                if not invoice:
                    errors.append(f"ID {invoice_id}: Faktura nie znaleziona")
                    error_count += 1
                    continue
                
                if invoice[1] and invoice[1].strip():
                    errors.append(f"ID {invoice_id}: Już ma link")
                    error_count += 1
                    continue
                
                # Update drive link
                cursor.execute("""
                    UPDATE faktury 
                    SET drive_link = ?, 
                        updated_at = ?,
                        sheets_synced = 0
                    WHERE id = ?
                """, (drive_link, datetime.now().isoformat(), invoice_id))
                
                success_count += 1
                
            except Exception as e:
                errors.append(f"ID {invoice_id}: {str(e)}")
                error_count += 1
        
        conn.commit()
        conn.close()
        
        logger.info(f"✅ Bulk drive links update: {success_count} success, {error_count} errors by user {user['username']}")
        
        return jsonify({
            'success': True,
            'message': f'Przetworzono {success_count + error_count} pozycji',
            'success_count': success_count,
            'error_count': error_count,
            'errors': errors[:10]  # Limit to first 10 errors
        })
        
    except Exception as e:
        logger.error(f"❌ Error in bulk drive links: {e}")
        return jsonify({'error': str(e)}), 500

@drive_links_bp.route('/api/remove-link', methods=['POST'])
def api_remove_link():
    """API endpoint to remove Google Drive link from an invoice"""
    try:
        user = get_current_user()
        
        # Check permissions (only admin can remove links)
        if 'admin' not in user['permissions']:
            return jsonify({'error': 'Brak uprawnień administratora'}), 403
        
        data = request.get_json()
        invoice_id = data.get('invoice_id')
        
        if not invoice_id:
            return jsonify({'error': 'Brak ID faktury'}), 400
        
        conn = sqlite3.connect(get_database_path())
        cursor = conn.cursor()
        
        # Check if invoice exists
        cursor.execute("""
            SELECT kontrahent, numer_faktury, drive_link 
            FROM faktury 
            WHERE id = ? AND deleted_at IS NULL
        """, (invoice_id,))
        
        invoice = cursor.fetchone()
        if not invoice:
            conn.close()
            return jsonify({'error': 'Faktura nie znaleziona'}), 404
        
        # Remove drive link
        cursor.execute("""
            UPDATE faktury 
            SET drive_link = NULL, 
                updated_at = ?,
                sheets_synced = 0
            WHERE id = ?
        """, (datetime.now().isoformat(), invoice_id))
        
        conn.commit()
        conn.close()
        
        logger.info(f"✅ Removed drive link for invoice {invoice_id} by admin {user['username']}")
        
        return jsonify({
            'success': True,
            'message': f'Usunięto link Google Drive z faktury {invoice[1]}'
        })
        
    except Exception as e:
        logger.error(f"❌ Error removing drive link: {e}")
        return jsonify({'error': str(e)}), 500
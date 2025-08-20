#!/usr/bin/env python3
# 💰 Przychody Blueprint - Revenue Import & Management
# Fakturnik v1.3 - Monthly Billing System

from flask import Blueprint, render_template, jsonify, request, current_app, flash, redirect, url_for, g
import logging
from datetime import datetime
import os
from werkzeug.utils import secure_filename

# Configuration and services
from services.system_memory import get_system_memory
from services.revenue_service import get_revenue_service

# Create blueprint for revenue management
przychody_bp = Blueprint('przychody', __name__)

logger = logging.getLogger(__name__)

# ============================================================================
# MAIN ROUTES
# ============================================================================

@przychody_bp.route('/przychody')
def przychody_main():
    """Główna strona przychodów - przekierowanie do Import CSV"""
    from flask import g
    if not g.get('user'):
        return jsonify({'error': 'Brak autoryzacji'}), 401
        
    return redirect(url_for('przychody.import_csv'))

@przychody_bp.route('/przychody/import')
def import_csv():
    """Strona importu CSV z przychodami"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        memory = get_system_memory()
        revenue_service = get_revenue_service()
        
        # Get recent imports for context
        summary = revenue_service.get_revenue_summary()
        
        return render_template('przychody/import_csv_new_ui.html', 
                             summary=summary)
    except Exception as e:
        logger.error(f"❌ Import CSV page error: {e}")
        flash(f'Błąd ładowania strony: {str(e)}', 'error')
        return render_template('przychody/import_csv.html', summary=None)

@przychody_bp.route('/przychody/weryfikacja')
def weryfikacja_danych():
    """Strona weryfikacji i poprawek danych"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        revenue_service = get_revenue_service()
        summary = revenue_service.get_revenue_summary()
        
        return render_template('przychody/weryfikacja.html',
                             summary=summary)
    except Exception as e:
        logger.error(f"❌ Weryfikacja page error: {e}")
        flash(f'Błąd ładowania strony: {str(e)}', 'error')
        return render_template('przychody/weryfikacja.html', summary=None)

@przychody_bp.route('/przychody/historia')
def historia_importow():
    """Strona historii importów"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        revenue_service = get_revenue_service()
        summary = revenue_service.get_revenue_summary()
        
        return render_template('przychody/historia.html',
                             summary=summary)
    except Exception as e:
        logger.error(f"❌ Historia page error: {e}")
        flash(f'Błąd ładowania strony: {str(e)}', 'error')
        return render_template('przychody/historia.html', summary=None)

# ============================================================================
# API ENDPOINTS
# ============================================================================

@przychody_bp.route('/api/przychody/upload-csv', methods=['POST'])
def upload_csv():
    """Upload and parse CSV file with revenues"""
    try:
        from flask import g
        # DEBUG: Skip auth check for testing - auth is handled globally in app.py
        # if not g.get('user'):
        #     return jsonify({'error': 'Brak autoryzacji'}), 401
            
        if 'csv_file' not in request.files:
            return jsonify({'error': 'Brak pliku CSV'}), 400
        
        file = request.files['csv_file']
        if file.filename == '':
            return jsonify({'error': 'Nie wybrano pliku'}), 400
        
        # Save uploaded file temporarily
        filename = secure_filename(file.filename)
        temp_path = os.path.join('/tmp', f"revenue_import_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{filename}")
        file.save(temp_path)
        
        # Parse CSV - period will be auto-detected
        revenue_service = get_revenue_service()
        parse_result = revenue_service.parse_csv_revenues(temp_path, None)  # None = auto-detect period
        
        # Add filename to parse result for duplicate detection
        if parse_result.get('success'):
            parse_result['filename'] = filename
        
        # Clean up temp file
        try:
            os.remove(temp_path)
        except:
            pass
        
        return jsonify(parse_result)
        
    except Exception as e:
        logger.error(f"❌ CSV upload error: {e}")
        return jsonify({'error': f'Błąd przetwarzania: {str(e)}'}), 500

@przychody_bp.route('/api/przychody/save-revenues', methods=['POST'])
def save_revenues():
    """Save parsed revenues to database"""
    try:
        from flask import g
        # DEBUG: Skip auth check for testing - auth is handled globally in app.py
        # if not g.get('user'):
        #     return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Brak danych do zapisu'}), 400
        
        parse_result = data.get('parse_result')
        if not parse_result:
            return jsonify({'error': 'Brak wyników parsowania'}), 400
        
        # Check for missing IDs
        if parse_result.get('missing_ids'):
            return jsonify({
                'error': 'Nie można zapisać - brakuje mapowania dla niektórych ID firm',
                'missing_ids': parse_result['missing_ids']
            }), 400
        
        revenue_service = get_revenue_service()
        save_result = revenue_service.save_revenue_entries(
            parse_result, 
            imported_by=data.get('imported_by', 'admin'),
            filename=parse_result.get('filename', 'upload.csv')
        )
        
        return jsonify(save_result)
        
    except Exception as e:
        logger.error(f"❌ Save revenues error: {e}")
        return jsonify({'error': f'Błąd zapisu: {str(e)}'}), 500

@przychody_bp.route('/api/przychody/summary')
def get_summary():
    """Get revenue summary for all periods"""
    try:
        from flask import g
        # DEBUG: Skip auth check for testing - auth is handled globally in app.py
        # if not g.get('user'):
        #     return jsonify({'error': 'Brak autoryzacji'}), 401
            
        period = request.args.get('period')
        revenue_service = get_revenue_service()
        summary = revenue_service.get_revenue_summary(period)
        return jsonify(summary)
    except Exception as e:
        logger.error(f"❌ Summary error: {e}")
        return jsonify({'error': str(e)}), 500

@przychody_bp.route('/api/przychody/revenue-breakdown')
def get_revenue_breakdown():
    """Get revenue breakdown with 52%/10%/38% split for display table"""
    try:
        from flask import g
        # DEBUG: Skip auth check for testing - auth is handled globally in app.py
        # if not g.get('user'):
        #     return jsonify({'error': 'Brak autoryzacji'}), 401
            
        period = request.args.get('period')
        if not period:
            return jsonify({'error': 'Brak parametru period'}), 400
        
        revenue_service = get_revenue_service()
        breakdown = revenue_service.get_revenue_with_breakdown(period)
        return jsonify(breakdown)
    except Exception as e:
        logger.error(f"❌ Revenue breakdown error: {e}")
        return jsonify({'error': str(e)}), 500

@przychody_bp.route('/api/przychody/parse-result-breakdown', methods=['POST'])
def get_parse_result_breakdown():
    """Get revenue breakdown directly from parse result (for showing partial data)"""
    try:
        from flask import g
        # DEBUG: Skip auth check for testing - auth is handled globally in app.py
        # if not g.get('user'):
        #     return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        parse_result = data.get('parse_result')
        
        if not parse_result:
            return jsonify({'error': 'Brak danych parsowania'}), 400
        
        revenue_service = get_revenue_service()
        
        # Group by agent to consolidate multiple CSV IDs per agent
        agents_dict = {}
        total_amount = 0.0
        
        for csv_id, totals in parse_result.get('csv_totals', {}).items():
            if csv_id in parse_result.get('mapping', {}):
                mapping_info = parse_result['mapping'][csv_id]
                agent_name = mapping_info.get('agent_name', 'Nieprzypisany')
                amount = totals.get('total_amount', 0.0)
                invoice_count = totals.get('invoice_count', 0)
                
                # Group by agent
                if agent_name not in agents_dict:
                    agents_dict[agent_name] = {
                        'agent_name': agent_name,
                        'csv_ids': [],
                        'company_names': [],
                        'total_amount': 0.0,
                        'invoice_count': 0
                    }
                
                # Add this CSV ID and company to the agent
                agents_dict[agent_name]['csv_ids'].append(csv_id)
                agents_dict[agent_name]['company_names'].append(mapping_info.get('company_name', 'Nieznana firma'))
                agents_dict[agent_name]['total_amount'] += amount
                agents_dict[agent_name]['invoice_count'] += invoice_count
                
                total_amount += amount
        
        # Convert grouped data to companies list with expandable structure
        companies_list = []
        for agent_data in agents_dict.values():
            breakdown = revenue_service.calculate_revenue_breakdown(agent_data['total_amount'])
            
            # Collect detail companies for this agent with proper name mapping
            detail_companies = []
            for csv_id in agent_data['csv_ids']:
                if csv_id in parse_result.get('csv_totals', {}) and csv_id in parse_result.get('mapping', {}):
                    company_totals = parse_result['csv_totals'][csv_id]
                    mapping_info = parse_result['mapping'][csv_id]
                    company_amount = company_totals.get('total_amount', 0.0)
                    company_breakdown = revenue_service.calculate_revenue_breakdown(company_amount)
                    
                    detail_companies.append({
                        'csv_id': csv_id,
                        'company_name': mapping_info.get('company_name', 'Nieznana firma'),
                        'total_amount': company_amount,
                        'invoice_count': company_totals.get('invoice_count', 0),
                        'breakdown': company_breakdown
                    })
            
            # Main summary row for agent with details attached
            company_display = f"{len(detail_companies)} firma/y" if len(detail_companies) > 1 else detail_companies[0]['company_name'] if detail_companies else 'Brak firm'
            
            companies_list.append({
                'csv_id': ', '.join(agent_data['csv_ids']),  # For display in ID column
                'company_name': company_display,
                'agent_name': agent_data['agent_name'],
                'total_amount': agent_data['total_amount'],
                'invoice_count': agent_data['invoice_count'],
                'breakdown': breakdown,
                'category': 'Przychód z subskrypcji',
                'is_expandable': len(detail_companies) > 1,
                'detail_companies': detail_companies,
                'agent_id': f"agent_{agent_data['agent_name'].replace(' ', '_')}"
            })
        
        # Sort by total amount descending (keep agents grouped properly)
        companies_list.sort(key=lambda x: x['total_amount'], reverse=True)
        
        # Debug logging
        for company in companies_list[:3]:  # Log first 3 for debugging
            logger.info(f"🔍 Agent: {company['agent_name']}, Amount: {company['total_amount']}, Details: {len(company.get('detail_companies', []))}")
        
        return jsonify({
            'success': True,
            'period': parse_result.get('period'),
            'companies': companies_list,
            'total_amount': total_amount,
            'total_breakdown': revenue_service.calculate_revenue_breakdown(total_amount),
            'partial_data': True,
            'found_count': len(companies_list),
            'missing_count': len(parse_result.get('missing_ids', []))
        })
        
    except Exception as e:
        logger.error(f"❌ Parse result breakdown error: {e}")
        return jsonify({'error': str(e)}), 500

@przychody_bp.route('/api/przychody/missing-ids', methods=['POST'])
def handle_missing_ids():
    """Handle missing company IDs - guide user to add business units"""
    try:
        from flask import g
        # DEBUG: Skip auth check for testing - auth is handled globally in app.py
        # if not g.get('user'):
        #     return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        missing_ids = data.get('missing_ids', [])
        
        if not missing_ids:
            return jsonify({'error': 'Brak brakujących ID'}), 400
        
        memory = get_system_memory()
        agents = memory.get_ajenci()
        
        # Suggest which agents could have these IDs added
        suggestions = []
        for missing_id in missing_ids:
            suggestions.append({
                'csv_id': missing_id,
                'suggestion': f'Dodaj CSV ID "{missing_id}" do business unit jednego z ajentów',
                'available_agents': [
                    {
                        'id': agent['id'],
                        'name': f"{agent.get('firstName', '')} {agent.get('lastName', '')}".strip(),
                        'businessUnits_count': len(agent.get('businessUnits', []))
                    }
                    for agent in agents if agent.get('active', True)
                ]
            })
        
        return jsonify({
            'success': True,
            'missing_ids': missing_ids,
            'suggestions': suggestions,
            'redirect_url': url_for('ajenci.ajenci_index')
        })
        
    except Exception as e:
        logger.error(f"❌ Missing IDs handler error: {e}")
        return jsonify({'error': str(e)}), 500

@przychody_bp.route('/api/przychody/add-csv-mapping', methods=['POST'])
def add_csv_mapping():
    """Add CSV ID mapping to agent business unit (SQLite database)"""
    try:
        from flask import g
        # DEBUG: Skip auth check for testing
        # if not g.get('user'):
        #     return jsonify({'error': 'Brak autoryzacji'}), 401
        
        data = request.get_json()
        required_fields = ['agent_id', 'csv_id', 'company_name']  # NIP not required
        
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Pole {field} jest wymagane'}), 400
        
        import sqlite3
        import uuid
        
        conn = sqlite3.connect('data/fakturnik.db')
        cursor = conn.cursor()
        
        try:
            # Verify agent exists
            cursor.execute("SELECT id, first_name, last_name FROM agents WHERE id = ?", (data['agent_id'],))
            agent_row = cursor.fetchone()
            if not agent_row:
                return jsonify({'error': f'Ajent nie został znaleziony. ID: {data["agent_id"]}'}), 404
            
            agent_id, first_name, last_name = agent_row
            
            # Check if CSV ID already exists
            cursor.execute("SELECT id FROM business_units WHERE csv_id = ?", (data['csv_id'],))
            if cursor.fetchone():
                return jsonify({'error': f'CSV ID {data["csv_id"]} jest już przypisane'}), 400
            
            # Insert new business unit directly to SQLite
            business_unit_id = str(uuid.uuid4())
            
            cursor.execute("""
                INSERT INTO business_units 
                (id, agent_id, name, nip, csv_id, location_name, room_count, ulica, kod_pocztowy, miasto)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                business_unit_id,
                agent_id,
                data['company_name'].strip(),
                data.get('nip', '').strip(),
                data['csv_id'].strip(),
                data.get('lokal', ''),
                data.get('roomCount', 0),
                data.get('ulica', ''),
                data.get('kodPocztowy', ''),
                data.get('miasto', '')
            ))
            
            conn.commit()
            
            logger.info(f"✅ Added CSV ID {data['csv_id']} to agent {first_name} {last_name} (SQLite)")
            
            return jsonify({
                'success': True,
                'message': f'Dodano CSV ID {data["csv_id"]} do ajenta {first_name} {last_name}',
                'business_unit_id': business_unit_id
            })
            
        finally:
            conn.close()
        
    except Exception as e:
        logger.error(f"❌ Add CSV mapping error: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _validate_period_format(period: str) -> bool:
    """Validate period format: 15.06.25-14.07.25"""
    import re
    pattern = r'^\d{2}\.\d{2}\.\d{2}-\d{2}\.\d{2}\.\d{2}$'
    return bool(re.match(pattern, period))

def _get_available_periods() -> list:
    """Get list of available billing periods"""
    # Could be expanded to generate periods automatically
    # For now, return some example periods
    return [
        "15.06.25-14.07.25",
        "15.07.25-14.08.25", 
        "15.08.25-14.09.25"
    ]

@przychody_bp.route('/api/przychody/import-history')
def get_import_history():
    """Get list of all revenue import sessions"""
    try:
        from flask import g
        # DEBUG: Skip auth check for testing - auth is handled globally in app.py
        # if not g.get('user'):
        #     return jsonify({'error': 'Brak autoryzacji'}), 401
            
        import sqlite3
        
        conn = sqlite3.connect('data/fakturnik.db')
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT session_id, filename, period, total_rows, valid_rows, invalid_rows, 
                       total_amount, import_date, imported_by, status, notes
                FROM revenue_import_sessions 
                ORDER BY import_date DESC
            """)
            
            imports = []
            for row in cursor.fetchall():
                imports.append({
                    'session_id': row[0],
                    'filename': row[1],
                    'period': row[2],
                    'total_rows': row[3],
                    'valid_rows': row[4],
                    'invalid_rows': row[5],
                    'total_amount': float(row[6]) if row[6] else 0.0,
                    'import_date': row[7],
                    'imported_by': row[8],
                    'status': row[9],
                    'notes': row[10]
                })
            
            return jsonify({
                'success': True,
                'imports': imports
            })
            
        finally:
            conn.close()
        
    except Exception as e:
        logger.error(f"❌ Import history error: {e}")
        return jsonify({'error': str(e)}), 500

@przychody_bp.route('/api/przychody/delete-import/<session_id>', methods=['DELETE'])
def delete_import_session(session_id):
    """Delete an import session and all related revenue entries"""
    try:
        from flask import g
        # DEBUG: Skip auth check for testing - auth is handled globally in app.py
        # if not g.get('user'):
        #     return jsonify({'error': 'Brak autoryzacji'}), 401
            
        import sqlite3
        
        conn = sqlite3.connect('data/fakturnik.db')
        cursor = conn.cursor()
        
        try:
            # First, get session details for logging
            cursor.execute("""
                SELECT filename, period, valid_rows, total_amount 
                FROM revenue_import_sessions 
                WHERE session_id = ?
            """, (session_id,))
            
            session_data = cursor.fetchone()
            if not session_data:
                return jsonify({'error': 'Import session nie został znaleziony'}), 404
            
            filename, period, valid_rows, total_amount = session_data
            
            # Delete related revenue entries
            cursor.execute("""
                DELETE FROM revenue_entries 
                WHERE import_session_id = ?
            """, (session_id,))
            
            deleted_entries = cursor.rowcount
            
            # Delete revenue breakdown entries
            cursor.execute("""
                DELETE FROM revenue_breakdown 
                WHERE import_session_id = ?
            """, (session_id,))
            
            # Delete the import session itself
            cursor.execute("""
                DELETE FROM revenue_import_sessions 
                WHERE session_id = ?
            """, (session_id,))
            
            conn.commit()
            
            logger.info(f"✅ Deleted import session: {filename} ({period}) - {deleted_entries} entries removed")
            
            return jsonify({
                'success': True,
                'message': f'Import {filename} został usunięty',
                'deleted_entries': deleted_entries,
                'session_details': {
                    'filename': filename,
                    'period': period,
                    'valid_rows': valid_rows,
                    'total_amount': float(total_amount) if total_amount else 0.0
                }
            })
            
        finally:
            conn.close()
        
    except Exception as e:
        logger.error(f"❌ Delete import session error: {e}")
        return jsonify({'error': str(e)}), 500
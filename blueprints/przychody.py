#!/usr/bin/env python3
# 💰 Przychody Blueprint - Revenue Import & Management
# Fakturnik v1.3 - Monthly Billing System

from flask import Blueprint, render_template, jsonify, request, current_app, flash, redirect, url_for, g
import logging
from datetime import datetime
import os
from werkzeug.utils import secure_filename

# Configuration and services
from services.system_memory_wrapper import get_system_memory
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
        
        return render_template('przychody/import_csv.html', 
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
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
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
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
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
            imported_by=data.get('imported_by', 'admin')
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
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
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
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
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
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        parse_result = data.get('parse_result')
        
        if not parse_result:
            return jsonify({'error': 'Brak danych parsowania'}), 400
        
        revenue_service = get_revenue_service()
        
        # Build companies list from parse result, only for mapped companies
        companies_list = []
        total_amount = 0.0
        
        for csv_id, totals in parse_result.get('csv_totals', {}).items():
            if csv_id in parse_result.get('mapping', {}):
                mapping_info = parse_result['mapping'][csv_id]
                amount = totals.get('total_amount', 0.0)
                breakdown = revenue_service.calculate_revenue_breakdown(amount)
                
                companies_list.append({
                    'csv_id': csv_id,
                    'company_name': mapping_info.get('company_name', 'Nieznana firma'),
                    'agent_name': mapping_info.get('agent_name', ''),
                    'total_amount': amount,
                    'invoice_count': totals.get('invoice_count', 0),
                    'breakdown': breakdown,
                    'category': 'Przychód z subskrypcji'
                })
                
                total_amount += amount
        
        # Sort by total amount descending
        companies_list.sort(key=lambda x: x['total_amount'], reverse=True)
        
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
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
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
            'redirect_url': url_for('ajenci.ajenci_page')
        })
        
    except Exception as e:
        logger.error(f"❌ Missing IDs handler error: {e}")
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
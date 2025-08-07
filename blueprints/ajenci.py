#!/usr/bin/env python3
# 👔 Ajenci Blueprint - Agents management
# Fakturnik v1.3 - Dedicated blueprint for agents without url_prefix

from flask import Blueprint, render_template, jsonify, request, current_app, flash, redirect, url_for, g
import logging
from datetime import datetime

# Configuration and services
from services.system_memory_wrapper import system_memory, get_system_memory

# Create blueprint WITHOUT url_prefix for clean URLs
ajenci_bp = Blueprint('ajenci', __name__)

logger = logging.getLogger(__name__)

@ajenci_bp.route('/ajenci')
def ajenci_page():
    """Strona zarządzania ajentami"""
    from flask import g
    if not g.get('user'):
        return jsonify({'error': 'Brak autoryzacji'}), 401
        
    memory = get_system_memory()
    ajenci = memory.get_ajenci()
    return render_template('manage/ajenci.html', ajenci=ajenci)

# === API ENDPOINTS ===

@ajenci_bp.route('/api/ajenci', methods=['GET'])
def get_ajenci():
    """Pobiera listę ajentów"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
        
        memory = get_system_memory()
        ajenci = memory.get_ajenci()
        return jsonify({'success': True, 'ajenci': ajenci})
    except Exception as e:
        logger.error(f"❌ Get ajenci error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@ajenci_bp.route('/api/ajenci', methods=['POST']) 
def add_ajent():
    """Dodaje nowego ajenta"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        memory = get_system_memory()
        
        # Validate required fields
        required_fields = ['firstName', 'lastName', 'email']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Pole {field} jest wymagane'}), 400
        
        success = memory.add_ajent(data)
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Dodano ajenta: {data["firstName"]} {data["lastName"]}'
            })
        else:
            return jsonify({'error': 'Nie udało się dodać ajenta'}), 400
            
    except Exception as e:
        logger.error(f"❌ Add ajent error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@ajenci_bp.route('/api/ajenci/<int:ajent_id>', methods=['PUT'])
def update_ajent(ajent_id):
    """Aktualizuje ajenta"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        memory = get_system_memory()
        
        success = memory.update_ajent(ajent_id, data)
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Zaktualizowano ajenta ID: {ajent_id}'
            })
        else:
            return jsonify({'error': 'Ajent nie istnieje'}), 404
            
    except Exception as e:
        logger.error(f"❌ Update ajent error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@ajenci_bp.route('/api/ajenci/<int:ajent_id>', methods=['DELETE'])
def delete_ajent(ajent_id):
    """Usuwa ajenta"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
        
        memory = get_system_memory()
        
        success = memory.remove_ajent(ajent_id)
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Usunięto ajenta ID: {ajent_id}'
            })
        else:
            return jsonify({'error': 'Ajent nie istnieje'}), 404
            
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

@ajenci_bp.route('/api/lokale', methods=['GET'])
def get_lokale():
    """Pobiera listę lokali z bazy danych"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
        
        import sqlite3
        conn = sqlite3.connect('data/fakturnik.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, nazwa, miasto, ulica, kod_pocztowy, 
                   sale_razem, sale_male, sale_duze, notatki, status, is_centrala
            FROM locations 
            WHERE deleted_at IS NULL 
            ORDER BY miasto, nazwa
        ''')
        
        lokale = []
        for row in cursor.fetchall():
            lokale.append({
                'id': row['id'],
                'nazwa': row['nazwa'],
                'miasto': row['miasto'],
                'ulica': row['ulica'],
                'kod_pocztowy': row['kod_pocztowy'],
                'sale': row['sale_razem'],  # Keep 'sale' field name for compatibility
                'sale_razem': row['sale_razem'],
                'sale_male': row['sale_male'],
                'sale_duze': row['sale_duze'],
                'notatki': row['notatki'],
                'status': row['status'],
                'is_centrala': bool(row['is_centrala'])
            })
        
        conn.close()
        return jsonify({'success': True, 'lokale': lokale})
        
    except Exception as e:
        logger.error(f'❌ Get lokale error: {e}')
        return jsonify({'error': f'Błąd: {str(e)}'}), 500
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@ajenci_bp.route('/api/ajenci/<int:ajent_id>/business-units', methods=['POST'])
def add_business_unit_to_ajent(ajent_id):
    """Dodaje jednostkę biznesową do ajenta"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'nip', 'csvId']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Pole {field} jest wymagane'}), 400
        
        memory = get_system_memory()
        
        # Get agent
        ajent = memory.get_ajent(ajent_id)
        if not ajent:
            return jsonify({'error': 'Ajent nie istnieje'}), 404
        
        # Initialize business units if not exists
        if 'businessUnits' not in ajent:
            ajent['businessUnits'] = []
        
        # Check if business unit with same csvId already exists for this agent
        existing_csvids = [bu.get('csvId') for bu in ajent['businessUnits']]
        if data['csvId'] in existing_csvids:
            return jsonify({'error': 'Firma z tym CSV ID jest już przypisana do ajenta'}), 400
        
        # Generate new ID for business unit
        import uuid
        business_unit = {
            'id': str(uuid.uuid4()),
            'name': data['name'].strip(),
            'nip': data['nip'].strip(),
            'csvId': data['csvId'].strip(),
            'lokal': data.get('lokal'),
            'roomCount': data.get('roomCount')
        }
        
        # Add business unit to agent
        ajent['businessUnits'].append(business_unit)
        
        success = memory.update_ajent(ajent_id, ajent)
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Dodano firmę: {business_unit["name"]}',
                'ajent': memory.get_ajent(ajent_id)
            })
        else:
            return jsonify({'error': 'Nie udało się dodać firmy'}), 500
            
    except Exception as e:
        logger.error(f"❌ Add business unit error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@ajenci_bp.route('/api/ajenci/<int:ajent_id>/business-units/<business_unit_id>', methods=['PUT'])
def update_business_unit_for_ajent(ajent_id, business_unit_id):
    """Aktualizuje jednostkę biznesową ajenta"""
    try:
        from flask import g
        if not g.get('user'):
            return jsonify({'error': 'Brak autoryzacji'}), 401
            
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'nip', 'csvId']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Pole {field} jest wymagane'}), 400
        
        memory = get_system_memory()
        
        # Get agent
        ajent = memory.get_ajent(ajent_id)
        if not ajent:
            return jsonify({'error': 'Ajent nie istnieje'}), 404
        
        # Check if business units exist
        if 'businessUnits' not in ajent:
            return jsonify({'error': 'Ajent nie ma przypisanych firm'}), 400
        
        # Find business unit to update
        business_units = ajent['businessUnits']
        unit_to_update = None
        unit_index = None
        for i, unit in enumerate(business_units):
            if unit.get('id') == business_unit_id:
                unit_to_update = unit
                unit_index = i
                break
        
        if not unit_to_update:
            return jsonify({'error': 'Firma nie jest przypisana do tego ajenta'}), 400
        
        # Check if csvId is unique (excluding current unit)
        existing_csvids = [bu.get('csvId') for i, bu in enumerate(business_units) if i != unit_index]
        if data['csvId'] in existing_csvids:
            return jsonify({'error': 'Firma z tym CSV ID już istnieje dla tego ajenta'}), 400
        
        # Update business unit
        unit_to_update.update({
            'name': data['name'].strip(),
            'nip': data['nip'].strip(),
            'csvId': data['csvId'].strip(),
            'lokal': data.get('lokal'),
            'roomCount': data.get('roomCount')
        })
        
        success = memory.update_ajent(ajent_id, ajent)
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Zaktualizowano firmę: {unit_to_update["name"]}',
                'ajent': memory.get_ajent(ajent_id)
            })
        else:
            return jsonify({'error': 'Nie udało się zaktualizować firmy'}), 500
            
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
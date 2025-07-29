#!/usr/bin/env python3
# ⚙️ Manage Blueprint - Administration and management
# Fakturnik v1.2 - Zarządzanie kategoriami, lokalami, statystykami

from flask import Blueprint, render_template, jsonify, request, current_app, flash, redirect, url_for
import logging
import os
from datetime import datetime

# Configuration and services
from config.settings import ARCHIVE_FOLDER
from services.system_memory import system_memory, get_system_memory, reload_system_memory
from utils.file_utils import get_archive_stats

# Create blueprint
manage_bp = Blueprint('manage', __name__, url_prefix='/manage')

logger = logging.getLogger(__name__)

@manage_bp.route('/')
def manage_index():
    """Główna strona zarządzania - modern layout"""
    memory = get_system_memory()
    from utils.text_utils import get_baza_kontrahentow_stats
    kontrahenci_stats = get_baza_kontrahentow_stats()
    
    return render_template('manage_modern.html',
                         kategorie=memory.get_kategorie(),
                         lokale=memory.get_lokale(),
                         kontrahenci_stats=kontrahenci_stats)

@manage_bp.route('/dashboard')
def dashboard():
    """Dashboard component"""
    try:
        stats = get_archive_stats()
        memory = get_system_memory()
        return render_template('manage/dashboard.html',
                             kategorie=memory.get_kategorie(),
                             lokale=memory.get_lokale(), 
                             stats=stats)
    except Exception as e:
        logger.error(f"❌ Dashboard error: {e}")
        memory = get_system_memory()
        return render_template('manage/dashboard.html',
                             kategorie=memory.get_kategorie(),
                             lokale=memory.get_lokale(),
                             stats={'total_files': 0, 'total_size_mb': 0})

@manage_bp.route('/kategorie')
def manage_kategorie_page():
    """Strona zarządzania kategoriami"""
    memory = get_system_memory()
    return render_template('manage/kategorie.html', kategorie=memory.get_kategorie())

@manage_bp.route('/lokale')
def manage_lokale_page():
    """Strona zarządzania lokalami"""  
    memory = get_system_memory()
    return render_template('manage/lokale.html', lokale=memory.get_lokale())

@manage_bp.route('/ajenci')
def manage_ajenci_page():
    """Strona zarządzania ajentami"""
    memory = get_system_memory()
    ajenci = memory.get_ajenci()
    return render_template('manage/ajenci.html', ajenci=ajenci)

@manage_bp.route('/kontrahenci')
def manage_kontrahenci_page():
    """Strona zarządzania kontrahentami AI"""
    try:
        from services.unified_learning import unified_learning
        memory = get_system_memory()
        kontrahenci = unified_learning.get_all_kontrahenci()
        stats = unified_learning.get_learning_stats()
        
        return render_template('manage/kontrahenci.html',
                             kontrahenci=kontrahenci,
                             stats=stats,
                             kategorie=memory.get_kategorie(),
                             lokale=memory.get_lokale())
    except Exception as e:
        logger.error(f"❌ Kontrahenci page error: {e}")
        memory = get_system_memory()
        return render_template('manage/kontrahenci.html',
                             kontrahenci=[],
                             stats={},
                             kategorie=memory.get_kategorie(),
                             lokale=memory.get_lokale())

@manage_bp.route('/statystyki')
def manage_statystyki_page():
    """Strona statystyk i analityki"""
    try:
        stats = get_archive_stats()
        from services.unified_learning import unified_learning
        memory = get_system_memory()
        learning_stats = unified_learning.get_learning_stats()
        
        return render_template('manage/statystyki.html',
                             stats=stats,
                             learning_stats=learning_stats,
                             kategorie=memory.get_kategorie(),
                             lokale=memory.get_lokale())
    except Exception as e:
        logger.error(f"❌ Statystyki error: {e}")
        memory = get_system_memory()
        return render_template('manage/statystyki.html',
                             stats={'total_files': 0},
                             learning_stats={},
                             kategorie=memory.get_kategorie(),
                             lokale=memory.get_lokale())

# === API ENDPOINTS ===

@manage_bp.route('/api/kategorie', methods=['POST'])
def add_kategoria():
    """Dodaje nową kategorię"""
    try:
        data = request.get_json()
        new_kategoria = data.get('nazwa', '').strip()  # Frontend wysyła 'nazwa'
        
        if not new_kategoria:
            return jsonify({'error': 'Nazwa kategorii nie może być pusta'}), 400
            
        current_categories = system_memory.get_kategorie()
        if new_kategoria in current_categories:
            return jsonify({'error': 'Kategoria już istnieje'}), 400
        
        # Add to system memory
        success = system_memory.add_kategoria(new_kategoria)
        
        if success:
            # Data is now loaded dynamically from system_memory
            return jsonify({'success': True, 'message': f'Dodano kategorię: {new_kategoria}'})
        else:
            return jsonify({'error': 'Nie udało się dodać kategorii'}), 500
            
    except Exception as e:
        logger.error(f"❌ Add kategoria error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@manage_bp.route('/api/kategorie/<kategoria>', methods=['DELETE'])
def delete_kategoria(kategoria):
    """Usuwa kategorię"""
    try:
        current_categories = system_memory.get_kategorie()
        if kategoria not in current_categories:
            return jsonify({'error': 'Kategoria nie istnieje'}), 404
        
        # Don't delete default categories
        default_categories = ['Marketing', 'Biuro', 'IT', 'Wynagrodzenia']
        if kategoria in default_categories:
            return jsonify({'error': 'Nie można usunąć domyślnej kategorii'}), 400
        
        success = system_memory.remove_kategoria(kategoria)
        
        if success:
            # Data is now loaded dynamically from system_memory
            return jsonify({'success': True, 'message': f'Usunięto kategorię: {kategoria}'})
        else:
            return jsonify({'error': 'Nie udało się usunąć kategorii'}), 500
            
    except Exception as e:
        logger.error(f"❌ Delete kategoria error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@manage_bp.route('/api/lokale', methods=['POST'])
def add_lokal():
    """Dodaje nowy lokal"""
    try:
        data = request.get_json()
        new_lokal = data.get('nazwa', '').strip()  # Frontend wysyła 'nazwa'
        
        if not new_lokal:
            return jsonify({'error': 'Nazwa lokalu nie może być pusta'}), 400
            
        current_lokale = system_memory.get_lokale()
        if new_lokal in current_lokale:
            return jsonify({'error': 'Lokal już istnieje'}), 400
        
        success = system_memory.add_lokal(new_lokal)
        
        if success:
            # Data is now loaded dynamically from system_memory
            return jsonify({'success': True, 'message': f'Dodano lokal: {new_lokal}'})
        else:
            return jsonify({'error': 'Nie udało się dodać lokalu'}), 500
            
    except Exception as e:
        logger.error(f"❌ Add lokal error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@manage_bp.route('/api/lokale/<lokal>', methods=['DELETE'])
def delete_lokal(lokal):
    """Usuwa lokal"""
    try:
        current_lokale = system_memory.get_lokale()
        if lokal not in current_lokale:
            return jsonify({'error': 'Lokal nie istnieje'}), 404
        
        # Don't delete CENTRALA
        if lokal == 'CENTRALA':
            return jsonify({'error': 'Nie można usunąć lokalu CENTRALA'}), 400
        
        success = system_memory.remove_lokal(lokal)
        
        if success:
            # Data is now loaded dynamically from system_memory
            return jsonify({'success': True, 'message': f'Usunięto lokal: {lokal}'})
        else:
            return jsonify({'error': 'Nie udało się usunąć lokalu'}), 500
            
    except Exception as e:
        logger.error(f"❌ Delete lokal error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@manage_bp.route('/stats')
def get_stats():
    """Zwraca statystyki systemu"""
    try:
        stats = get_archive_stats()
        
        # Add system memory stats
        memory = get_system_memory()
        stats.update({
            'kategorie_count': len(memory.get_kategorie()),
            'lokale_count': len(memory.get_lokale()),
            'kontrahenci_count': len(system_memory.memory.get('kontrahenci', {})),
            'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })
        
        return jsonify(stats)
        
    except Exception as e:
        logger.error(f"❌ Stats error: {e}")
        return jsonify({'error': f'Błąd pobierania statystyk: {str(e)}'}), 500

@manage_bp.route('/system-info')
def system_info():
    """Zwraca informacje o systemie"""
    try:
        memory = get_system_memory()
        info = {
            'version': 'v1.2',
            'architecture': 'Clean Modular',
            'kategorie': memory.get_kategorie(),
            'lokale': memory.get_lokale(),
            'upload_folder': ARCHIVE_FOLDER,
            'system_memory': {
                'status': 'Active',
                'kontrahenci_count': len(system_memory.memory.get('kontrahenci', {})),
                'bank_accounts_count': len(system_memory.memory.get('bank_accounts', {}))
            }
        }
        
        return jsonify(info)
        
    except Exception as e:
        logger.error(f"❌ System info error: {e}")
        return jsonify({'error': f'Błąd informacji systemowych: {str(e)}'}), 500

# === AJENCI API ENDPOINTS ===

@manage_bp.route('/api/ajenci', methods=['GET'])
def get_ajenci():
    """Pobiera listę ajentów"""
    try:
        memory = get_system_memory()
        ajenci = memory.get_ajenci()
        return jsonify({'success': True, 'ajenci': ajenci})
    except Exception as e:
        logger.error(f"❌ Get ajenci error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@manage_bp.route('/api/ajenci', methods=['POST']) 
def add_ajent():
    """Dodaje nowego ajenta"""
    try:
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

@manage_bp.route('/api/ajenci/<int:ajent_id>', methods=['PUT'])
def update_ajent(ajent_id):
    """Aktualizuje ajenta"""
    try:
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

@manage_bp.route('/api/ajenci/<int:ajent_id>', methods=['DELETE'])
def delete_ajent(ajent_id):
    """Usuwa ajenta"""
    try:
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

@manage_bp.route('/api/ajenci/<int:ajent_id>/lokale', methods=['POST'])
def assign_lokal_to_ajent(ajent_id):
    """Przypisuje lokal do ajenta"""
    try:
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

@manage_bp.route('/api/ajenci/<int:ajent_id>/lokale', methods=['DELETE'])
def remove_lokal_from_ajent(ajent_id):
    """Usuwa lokal od ajenta"""
    try:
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

@manage_bp.route('/api/lokale', methods=['GET'])
def get_lokale():
    """Pobiera listę lokali"""
    try:
        memory = get_system_memory()
        lokale = memory.get_lokale()
        return jsonify({'success': True, 'lokale': lokale})
    except Exception as e:
        logger.error(f"❌ Get lokale error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@manage_bp.route('/api/reload', methods=['POST'])
def reload_memory():
    """Przeładowuje SystemMemory z dysku"""
    try:
        reload_system_memory()
        return jsonify({'success': True, 'message': 'SystemMemory przeładowany'})
    except Exception as e:
        logger.error(f"❌ Reload memory error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@manage_bp.route('/kontrahenci/list')
def list_kontrahenci():
    """Lista wszystkich kontrahentów z systemu uczenia"""
    try:
        from services.unified_learning import unified_learning
        
        kontrahenci = unified_learning.get_all_kontrahenci()
        
        return jsonify({
            'success': True,
            'kontrahenci': kontrahenci,
            'count': len(kontrahenci)
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania kontrahentów: {e}")
        return jsonify({'error': f'Błąd pobierania kontrahentów: {str(e)}'}), 500

@manage_bp.route('/kontrahenci/<kontrahent_key>', methods=['DELETE'])
def delete_kontrahent(kontrahent_key):
    """Usuwa kontrahenta z systemu uczenia"""
    try:
        kontrahenci = system_memory.memory.get('kontrahenci', {})
        
        if kontrahent_key not in kontrahenci:
            return jsonify({'error': 'Kontrahent nie istnieje'}), 404
        
        kontrahent_name = kontrahenci[kontrahent_key].get('name', kontrahent_key)
        del kontrahenci[kontrahent_key]
        system_memory.save()
        
        logger.info(f"🗑️ Usunięto kontrahenta: {kontrahent_name}")
        
        return jsonify({
            'success': True,
            'message': f'Usunięto kontrahenta: {kontrahent_name}'
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd usuwania kontrahenta: {e}")
        return jsonify({'error': f'Błąd usuwania kontrahenta: {str(e)}'}), 500

@manage_bp.route('/kontrahenci/<kontrahent_key>/suggestions', methods=['PUT'])  
def update_kontrahent_suggestions(kontrahent_key):
    """Aktualizuje sugestie dla kontrahenta"""
    try:
        data = request.get_json()
        new_kategoria = data.get('kategoria')
        new_lokal = data.get('lokal')
        
        kontrahenci = system_memory.memory.get('kontrahenci', {})
        if kontrahent_key not in kontrahenci:
            return jsonify({'error': 'Kontrahent nie istnieje'}), 404
        
        kontrahent_entry = kontrahenci[kontrahent_key]
        
        if 'suggestions' not in kontrahent_entry:
            kontrahent_entry['suggestions'] = {}
        if 'confidence_scores' not in kontrahent_entry:
            kontrahent_entry['confidence_scores'] = {}
        
        updated = []
        if new_kategoria:
            kontrahent_entry['suggestions']['kategoria'] = new_kategoria
            kontrahent_entry['confidence_scores']['kategoria'] = 1.0  # Manual = high confidence
            updated.append('kategoria')
        
        if new_lokal:
            kontrahent_entry['suggestions']['lokal'] = new_lokal
            kontrahent_entry['confidence_scores']['lokal'] = 1.0
            updated.append('lokal')
        
        kontrahent_entry['last_updated'] = datetime.now().isoformat()
        system_memory.save()
        
        logger.info(f"✏️ Zaktualizowano kontrahenta {kontrahent_entry.get('name')}: {', '.join(updated)}")
        
        return jsonify({
            'success': True,
            'message': f'Zaktualizowano: {", ".join(updated)}',
            'updated_fields': updated
        })
        
    except Exception as e:
        logger.error(f"❌ Błąd aktualizacji kontrahenta: {e}")
        return jsonify({'error': f'Błąd aktualizacji: {str(e)}'}), 500

# ==================== USER MANAGEMENT ROUTES ====================

@manage_bp.route('/users')
def users_list():
    """Lista użytkowników"""
    auth = current_app.auth_manager
    users = auth.list_users()
    return render_template('manage_users.html', users=users)

@manage_bp.route('/users/add', methods=['GET', 'POST'])
def add_user():
    """Dodawanie nowego użytkownika"""
    auth = current_app.auth_manager
    
    if request.method == 'POST':
        # Get form data
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        role = request.form.get('role', 'user')
        password = request.form.get('password', '')
        
        # Validate
        if not username or not email or not password:
            flash('Nazwa użytkownika, email i hasło są wymagane', 'danger')
        elif len(password) < 6:
            flash('Hasło musi mieć minimum 6 znaków', 'danger')
        else:
            # Create user
            success = auth.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                role=role
            )
            
            if success:
                flash(f'Użytkownik {username} został utworzony', 'success')
                return redirect(url_for('manage.users_list'))
            else:
                flash('Użytkownik o tej nazwie już istnieje', 'danger')
    
    return render_template('manage_user_form.html', user=None)

@manage_bp.route('/users/<username>/edit', methods=['GET', 'POST'])
def edit_user(username):
    """Edycja użytkownika"""
    auth = current_app.auth_manager
    user = auth.get_user(username)
    
    if not user:
        flash('Użytkownik nie istnieje', 'danger')
        return redirect(url_for('manage.users_list'))
    
    if request.method == 'POST':
        # Get form data
        email = request.form.get('email', '').strip()
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        role = request.form.get('role', 'user')
        active = request.form.get('active') == 'on'
        new_password = request.form.get('new_password', '')
        
        # Prepare update data
        update_data = {
            'email': email,
            'first_name': first_name,
            'last_name': last_name,
            'role': role,
            'active': active
        }
        
        # Update password if provided
        if new_password and len(new_password) >= 6:
            update_data['password'] = new_password
        
        # Update user
        success = auth.update_user(username, **update_data)
        
        if success:
            flash(f'Użytkownik {username} został zaktualizowany', 'success')
            return redirect(url_for('manage.users_list'))
        else:
            flash('Błąd podczas aktualizacji użytkownika', 'danger')
    
    return render_template('manage_user_form.html', user=user)

@manage_bp.route('/users/<username>/toggle', methods=['POST'])
def toggle_user(username):
    """Włącz/wyłącz użytkownika"""
    auth = current_app.auth_manager
    user = auth.get_user(username)
    
    if not user:
        return jsonify({'error': 'Użytkownik nie istnieje'}), 404
    
    # Don't disable admin
    if username == 'admin':
        return jsonify({'error': 'Nie można wyłączyć konta administratora'}), 400
    
    # Toggle active status
    new_status = not user.get('active', True)
    success = auth.update_user(username, active=new_status)
    
    if success:
        status_text = 'włączony' if new_status else 'wyłączony'
        return jsonify({
            'success': True,
            'message': f'Użytkownik {username} został {status_text}',
            'active': new_status
        })
    else:
        return jsonify({'error': 'Błąd podczas zmiany statusu'}), 500
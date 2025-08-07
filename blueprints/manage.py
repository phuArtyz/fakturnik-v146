#!/usr/bin/env python3
# ⚙️ Manage Blueprint - Administration and management
# Fakturnik v1.2 - Zarządzanie kategoriami, lokalami, statystykami

from flask import Blueprint, render_template, jsonify, request, current_app, flash, redirect, url_for, g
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

@manage_bp.route('/manage_dashboard')  # Changed from '/' to avoid conflict  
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
    if not g.get('user'):
        return jsonify({'error': 'Brak autoryzacji'}), 401
    
    user_permissions = g.user.get('permissions', [])
    if 'manage_categories' not in user_permissions:
        return jsonify({'error': 'Brak uprawnień do zarządzania kategoriami'}), 403
    
    try:
        data = request.get_json()
        new_kategoria = data.get('nazwa', '').strip()  # Frontend wysyła 'nazwa'
        
        if not new_kategoria:
            return jsonify({'error': 'Nazwa kategorii nie może być pusta'}), 400
            
        # system_memory.add_kategoria already checks for duplicates
        
        # Add to system memory with default values
        billing_type = data.get('billingType', 'Brak')
        multiplier = float(data.get('multiplier', 1.0))
        success = system_memory.add_kategoria(new_kategoria, billing_type, multiplier)
        
        if success:
            # Data is now loaded dynamically from system_memory
            return jsonify({'success': True, 'message': f'Dodano kategorię: {new_kategoria}'})
        else:
            # add_kategoria returns False if category already exists
            return jsonify({'error': 'Kategoria już istnieje'}), 400
            
    except Exception as e:
        logger.error(f"❌ Add kategoria error: {e}")
        return jsonify({'error': f'Błąd: {str(e)}'}), 500

@manage_bp.route('/api/kategorie/<kategoria>', methods=['DELETE'])
def delete_kategoria(kategoria):
    """Usuwa kategorię"""
    if not g.get('user'):
        return jsonify({'error': 'Brak autoryzacji'}), 401
    
    user_permissions = g.user.get('permissions', [])
    if 'manage_categories' not in user_permissions:
        return jsonify({'error': 'Brak uprawnień do zarządzania kategoriami'}), 403
    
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
        sale = data.get('sale', 1)  # Frontend wysyła 'sale'
        notatki = data.get('notatki', '')
        
        if not new_lokal:
            return jsonify({'error': 'Nazwa lokalu nie może być pusta'}), 400
            
        current_lokale = [l['nazwa'] if isinstance(l, dict) else l for l in system_memory.get_lokale()]
        if new_lokal in current_lokale:
            return jsonify({'error': 'Lokal już istnieje'}), 400
        
        # Create lokal structure
        lokal_data = {
            'nazwa': new_lokal,
            'sale': int(sale) if sale else 1,
            'notatki': notatki
        }
        success = system_memory.add_lokal(lokal_data)
        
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

@manage_bp.route('/api/lokale/<lokal>', methods=['PUT'])
def edit_lokal(lokal):
    """Edytuje lokal"""
    try:
        data = request.get_json()
        new_nazwa = data.get('nazwa', '').strip()
        sale = data.get('sale', 1)
        notatki = data.get('notatki', '')
        
        if not new_nazwa:
            return jsonify({'error': 'Nazwa lokalu nie może być pusta'}), 400
            
        # Find and update lokal
        current_lokale = system_memory.get_lokale()
        updated_lokale = []
        found = False
        
        for l in current_lokale:
            if isinstance(l, dict):
                if l['nazwa'] == lokal:
                    # Update existing lokal
                    updated_lokale.append({
                        'nazwa': new_nazwa,
                        'sale': int(sale) if sale else 1,
                        'notatki': notatki
                    })
                    found = True
                else:
                    updated_lokale.append(l)
            else:
                # Old format string
                if l == lokal:
                    updated_lokale.append({
                        'nazwa': new_nazwa,
                        'sale': int(sale) if sale else 1,
                        'notatki': notatki
                    })
                    found = True
                else:
                    updated_lokale.append(l)
        
        if not found:
            return jsonify({'error': 'Lokal nie istnieje'}), 404
        
        success = system_memory.update_lokale(updated_lokale)
        
        if success:
            return jsonify({'success': True, 'message': f'Zaktualizowano lokal: {new_nazwa}'})
        else:
            return jsonify({'error': 'Nie udało się zaktualizować lokalu'}), 500
            
    except Exception as e:
        logger.error(f"❌ Edit lokal error: {e}")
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
    from flask import g
    if not g.get('user'):
        return redirect(url_for('auth.login'))
    user_permissions = g.user.get('permissions', [])
    if 'manage_users' not in user_permissions:
        flash('Brak uprawnień do zarządzania użytkownikami', 'danger')
        return redirect(url_for('main.index'))
    
    auth = current_app.auth_manager
    users = auth.list_users()
    return render_template('manage_users.html', users=users)

@manage_bp.route('/users/add', methods=['GET', 'POST'])
def add_user():
    """Dodawanie nowego użytkownika"""
    from flask import g
    if not g.get('user'):
        return redirect(url_for('auth.login'))
    user_permissions = g.user.get('permissions', [])
    if 'manage_users' not in user_permissions:
        flash('Brak uprawnień do dodawania użytkowników', 'danger')
        return redirect(url_for('main.index'))
        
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
        elif role == 'admin' and g.user.get('role') != 'admin':
            flash('Tylko admin może tworzyć innych adminów', 'danger')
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
    from flask import g
    if not g.get('user'):
        return redirect(url_for('auth.login'))
    user_permissions = g.user.get('permissions', [])
    if 'manage_users' not in user_permissions:
        flash('Brak uprawnień do edycji użytkowników', 'danger')
        return redirect(url_for('main.index'))
        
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
        
        # Validate role change
        if role == 'admin' and g.user.get('role') != 'admin':
            flash('Tylko admin może przypisywać rolę admin', 'danger')
            return render_template('manage_user_form.html', user=user)
        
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
    from flask import g
    if not g.get('user'):
        return jsonify({'error': 'Brak autoryzacji'}), 401
    user_permissions = g.user.get('permissions', [])
    if 'manage_users' not in user_permissions:
        return jsonify({'error': 'Brak uprawnień do zarządzania użytkownikami'}), 403
        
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

@manage_bp.route('/users/<username>/delete', methods=['DELETE'])
def delete_user(username):
    """Usuń użytkownika"""
    from flask import g
    logger.info(f"DELETE request for user: {username}")
    
    if not g.get('user'):
        logger.error("No user in g - unauthorized")
        return jsonify({'error': 'Brak autoryzacji'}), 401
    
    user_permissions = g.user.get('permissions', [])
    logger.info(f"User permissions: {user_permissions}")
    
    if 'manage_users' not in user_permissions:
        logger.error("User lacks manage_users permission")
        return jsonify({'error': 'Brak uprawnień do usuwania użytkowników'}), 403
        
    # Skip the get_user check and go directly to file check
    auth = current_app.auth_manager
    
    # Don't delete admin
    if username == 'admin':
        return jsonify({'error': 'Nie można usunąć konta administratora'}), 400
    
    # Delete user - force reload to avoid cache issues
    import json
    import os
    users_file = auth.users_file
    logger.info(f"Reading users file directly: {users_file}")
    
    with open(users_file, 'r', encoding='utf-8') as f:
        users_data = json.load(f)
    
    logger.info(f"Loaded users data, keys: {list(users_data.keys())}")
    
    if username in users_data:
        logger.info(f"Deleting user {username}")
        del users_data[username]
        
        # Save directly to file
        with open(users_file, 'w', encoding='utf-8') as f:
            json.dump(users_data, f, indent=2, ensure_ascii=False)
        
        # Clear cache
        auth._users_cache = None
        auth._cache_timestamp = None
        
        logger.info(f"User deleted: {username} by {g.user.get('username')}")
        return jsonify({'success': True})
    else:
        logger.error(f"Username {username} not found in users_data")
        return jsonify({'error': 'Błąd podczas usuwania użytkownika'}), 500

# === PERMISSIONS MANAGEMENT ===

@manage_bp.route('/users/<username>/permissions')
def user_permissions(username):
    """Strona zarządzania uprawnieniami użytkownika"""
    if not g.get('user'):
        return redirect(url_for('auth.login'))
    
    # Only users with manage_users permission can manage permissions
    user_permissions = g.user.get('permissions', [])
    if 'manage_users' not in user_permissions:
        flash('Brak uprawnień do zarządzania uprawnieniami', 'danger')
        return redirect(url_for('manage.users_list'))
    
    # Get user data
    from auth.auth_manager import AuthManager
    auth = AuthManager()
    user = auth.get_user(username)
    
    if not user:
        flash('Użytkownik nie istnieje', 'danger')
        return redirect(url_for('manage.users_list'))
    
    # Get all available permissions
    all_permissions = get_all_available_permissions()
    
    return render_template('manage/user_permissions.html', 
                         user=user, 
                         all_permissions=all_permissions)

@manage_bp.route('/users/<username>/permissions', methods=['POST'])
def update_user_permissions(username):
    """Aktualizuj uprawnienia użytkownika"""
    if not g.get('user'):
        return jsonify({'error': 'Brak autoryzacji'}), 401
    
    user_permissions = g.user.get('permissions', [])
    if 'manage_users' not in user_permissions:
        return jsonify({'error': 'Brak uprawnień'}), 403
    
    try:
        from auth.auth_manager import AuthManager
        auth = AuthManager()
        
        # Get new permissions from form
        data = request.get_json()
        new_permissions = data.get('permissions', [])
        
        # Update user permissions
        success = auth.update_user(username, permissions=new_permissions)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Zaktualizowano uprawnienia dla {username}',
                'permissions': new_permissions
            })
        else:
            return jsonify({'error': 'Nie udało się zaktualizować uprawnień'}), 500
            
    except Exception as e:
        logger.error(f"❌ Error updating permissions: {e}")
        return jsonify({'error': str(e)}), 500

def get_all_available_permissions():
    """Zwraca wszystkie dostępne uprawnienia pogrupowane"""
    return {
        'Faktury': [
            {'code': 'view_all_invoices', 'name': 'Wszystkie faktury', 'description': 'Przeglądanie wszystkich faktur'},
            {'code': 'view_own_invoices', 'name': 'Własne faktury', 'description': 'Przeglądanie tylko własnych faktur'},
            {'code': 'add_invoices', 'name': 'Dodawanie faktur', 'description': 'Możliwość dodawania nowych faktur'},
            {'code': 'edit_invoices', 'name': 'Edycja wszystkich', 'description': 'Edycja wszystkich faktur'},
            {'code': 'edit_own_invoices', 'name': 'Edycja własnych', 'description': 'Edycja tylko własnych faktur'},
            {'code': 'delete_invoices', 'name': 'Usuwanie faktur', 'description': 'Możliwość usuwania faktur'},
            {'code': 'verify_invoices', 'name': 'Weryfikacja', 'description': 'Weryfikacja faktur (tylko admin/centrala)'},
        ],
        'Zarządzanie': [
            {'code': 'manage_users', 'name': 'Użytkownicy', 'description': 'Zarządzanie kontami użytkowników'},
            {'code': 'manage_categories', 'name': 'Kategorie', 'description': 'Zarządzanie kategoriami wydatków'},
            {'code': 'manage_locations', 'name': 'Lokale', 'description': 'Zarządzanie lokalami'},
            {'code': 'manage_settings', 'name': 'Ustawienia', 'description': 'Zarządzanie ustawieniami systemu'},
            {'code': 'export_data', 'name': 'Export danych', 'description': 'Eksport danych do plików'},
        ],
        'Interfejs': [
            {'code': 'view_sidebar_manage', 'name': 'Menu Zarządzanie', 'description': 'Widoczność sekcji zarządzania'},
            {'code': 'view_sidebar_stats', 'name': 'Menu Statystyki', 'description': 'Widoczność menu przychody/statystyki'},
            {'code': 'view_sidebar_bilanse', 'name': 'Menu Bilanse', 'description': 'Widoczność menu bilansów administracyjnych'},
            {'code': 'view_advanced_table', 'name': 'Zaawansowana tabela', 'description': 'Dostęp do zaawansowanych funkcji tabeli'},
            {'code': 'use_bulk_actions', 'name': 'Akcje grupowe', 'description': 'Możliwość wykonywania akcji na wielu elementach'},
        ],
        'Bilanse': [
            {'code': 'view_own_bilanse', 'name': 'Własne bilanse', 'description': 'Przeglądanie własnych rozliczeń (dla agentów)'},
        ]
    }
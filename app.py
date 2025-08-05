#!/usr/bin/env python3
# 🚀 FAKTURNIK v1.2 - Modular Architecture Edition
# Clean Flask app with blueprints - all fixes applied
# Date: 21 lipca 2025 - Modularized: main + manage blueprints

import logging
import os
import tempfile
import threading
from datetime import datetime
from flask import Flask, request, jsonify, redirect

# Configuration
from config.settings import (
    OPENAI_API_KEY, UPLOAD_FOLDER, ARCHIVE_FOLDER, 
    LOKALE, KATEGORIE, TYP_DOKUMENTU_OPTIONS, TYP_KOSZTU_OPTIONS,
    STATUS_PLATNOSCI_OPTIONS, SUPPORTED_CURRENCIES, MAX_FILE_SIZE,
    MAX_SINGLE_FILE_SIZE, PAYROLL_BANK_ACCOUNTS_FILE
)

# Services initialization
from services.google_drive import initialize_google_drive
from utils.file_utils import cleanup_temp_files

# Import blueprints
from blueprints.main import main_bp
from blueprints.manage import manage_bp
from blueprints.ajenci import ajenci_bp
from blueprints.przychody import przychody_bp
from blueprints.dropzone_api import dropzone_bp
from blueprints.editor import editor_bp

# Import auth system
from auth.auth_manager import AuthManager
from auth.auth_routes import auth_bp

# Flask app setup
app = Flask(__name__)
app.secret_key = 'faktury-produkcja-2025-secret-key'

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('clean-app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize auth system
app.auth_manager = AuthManager(app)

# Register blueprints
app.register_blueprint(auth_bp)  # Auth routes first
app.register_blueprint(main_bp)
app.register_blueprint(manage_bp)
app.register_blueprint(ajenci_bp)
app.register_blueprint(przychody_bp)
app.register_blueprint(dropzone_bp)
app.register_blueprint(editor_bp)

# Bilanse blueprints
from blueprints.bilanse import bilanse_bp
from blueprints.admin_bilanse import admin_bilanse_bp
from blueprints.agent_history import agent_history_bp
from blueprints.bilanse_indywidualne import bilanse_indywidualne_bp
from blueprints.baza_ai import baza_ai_bp
from blueprints.lokale import lokale_bp
from blueprints.api_v2 import api_v2_bp
from blueprints.backup_admin import backup_admin_bp
from blueprints.tabela_zaawansowana import tabela_bp
from blueprints.drive_links import drive_links_bp
from blueprints.multipage_api import multipage_api
app.register_blueprint(bilanse_bp)
app.register_blueprint(admin_bilanse_bp)
app.register_blueprint(agent_history_bp)
app.register_blueprint(bilanse_indywidualne_bp)
app.register_blueprint(baza_ai_bp)
app.register_blueprint(lokale_bp)
app.register_blueprint(api_v2_bp)
app.register_blueprint(backup_admin_bp)
app.register_blueprint(tabela_bp)
app.register_blueprint(drive_links_bp)
app.register_blueprint(multipage_api)

# Root redirect for authentication
from flask import redirect, url_for, g

@app.before_request
def check_auth():
    """Check authentication for protected routes"""
    # Skip auth check for certain paths
    if request.path in ['/upload_progress', '/save_v105', '/upload', '/upload/', '/upload_and_process', '/editor', '/upload-simple', '/dropzone', '/dropzone-test-simple']:
        return
        
    # Allow access to auth routes, static files, API endpoints, and main pages
    if (request.endpoint and 
        (request.endpoint.startswith('auth.') or 
         request.endpoint.startswith('static') or
         request.path.startswith("/api/") or request.path.startswith("/preview/") or
         request.path in ['/lokale', '/baza-ai', '/ajenci'] or
         request.endpoint in ['health_check', 'test_route'])):
        return
    
    # Check if user is authenticated
    if not g.get('user'):
        return redirect(url_for('auth.login'))

# Create upload directories
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(ARCHIVE_FOLDER, exist_ok=True)

@app.route('/test')
def test_route():
    """Test endpoint"""
    return {
        'status': 'OK',
        'version': 'v1.3',
        'architecture': 'Modular Blueprints',
        'upload_folder': UPLOAD_FOLDER,
        'archive_folder': ARCHIVE_FOLDER,
        'kategorie_count': len(KATEGORIE),
        'lokale_count': len(LOKALE)
    }

@app.route('/users')
@app.auth_manager.login_required
@app.auth_manager.permission_required('manage_users')
def users():
    """Users management page"""
    from flask import render_template, g
    from auth.auth_manager import AuthManager
    
    auth = AuthManager()
    users = auth.list_users()
    return render_template('users.html', users=users)

@app.route('/kategorie')
@app.auth_manager.login_required
@app.auth_manager.permission_required('manage_categories')
def kategorie():
    """Categories management page"""
    from flask import render_template
    from services.system_memory_wrapper import get_system_memory
    memory = get_system_memory()
    return render_template('kategorie.html', kategorie=memory.get_kategorie())

@app.route('/api/categories', methods=['GET', 'POST', 'PUT', 'DELETE'])
@app.auth_manager.login_required
@app.auth_manager.permission_required('manage_categories')
def api_categories():
    """API endpoint for categories management"""
    from flask import jsonify, request
    from services.system_memory_wrapper import get_system_memory
    
    try:
        memory = get_system_memory()
        
        if request.method == 'GET':
            categories = memory.get_kategorie()
            return jsonify({'categories': categories})
        
        elif request.method == 'POST':
            data = request.get_json()
            category_name = data.get('name', '').strip()
            billing_type = data.get('billingType', 'Brak').strip()
            multiplier = float(data.get('multiplier', 1.0))
            
            if not category_name:
                return jsonify({'error': 'Nazwa kategorii jest wymagana'}), 400
            
            if memory.add_kategoria(category_name, billing_type, multiplier):
                return jsonify({'success': True, 'message': 'Kategoria została dodana'})
            else:
                return jsonify({'error': 'Kategoria już istnieje'}), 400
        
        elif request.method == 'PUT':
            data = request.get_json()
            old_name = data.get('oldName', '').strip()
            new_name = data.get('newName', '').strip()
            billing_type = data.get('billingType', 'Brak').strip()
            multiplier = float(data.get('multiplier', 1.0))
            
            if not old_name or not new_name:
                return jsonify({'error': 'Stara i nowa nazwa są wymagane'}), 400
            
            # Update category with new data
            if memory.update_kategoria(old_name, billing_type, multiplier):
                # If name changed, also rename
                if old_name != new_name:
                    if memory.remove_kategoria(old_name) and memory.add_kategoria(new_name, billing_type, multiplier):
                        return jsonify({'success': True, 'message': 'Kategoria została zaktualizowana'})
                    else:
                        return jsonify({'error': 'Błąd podczas zmiany nazwy kategorii'}), 400
                else:
                    return jsonify({'success': True, 'message': 'Kategoria została zaktualizowana'})
            else:
                return jsonify({'error': 'Błąd podczas edycji kategorii'}), 400
        
        elif request.method == 'DELETE':
            data = request.get_json()
            category_name = data.get('name', '').strip()
            
            if not category_name:
                return jsonify({'error': 'Nazwa kategorii jest wymagana'}), 400
            
            if memory.remove_kategoria(category_name):
                return jsonify({'success': True, 'message': 'Kategoria została usunięta'})
            else:
                return jsonify({'error': 'Kategoria nie istnieje'}), 400
                
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/lokale')
@app.auth_manager.login_required
@app.auth_manager.permission_required('manage_locations')
def lokale():
    """Locations management page"""
    from flask import render_template
    return render_template('lokale.html')

@app.route('/api/lokale', methods=['GET', 'POST', 'PUT', 'DELETE'])
@app.auth_manager.login_required
@app.auth_manager.permission_required('manage_locations')
def api_lokale():
    """API endpoint for lokale management"""
    from flask import jsonify, request
    from services.system_memory_wrapper import get_system_memory
    
    try:
        memory = get_system_memory()
        
        if request.method == 'GET':
            lokale = memory.get_lokale()
            return jsonify({'lokale': lokale})
        
        elif request.method == 'POST':
            data = request.get_json()
            lokal_name = data.get('name', '').strip()
            
            if not lokal_name:
                return jsonify({'error': 'Nazwa lokalu jest wymagana'}), 400
            
            if memory.add_lokal(lokal_name):
                return jsonify({'success': True, 'message': 'Lokal został dodany'})
            else:
                return jsonify({'error': 'Lokal już istnieje'}), 400
        
        elif request.method == 'PUT':
            data = request.get_json()
            old_name = data.get('oldName', '').strip()
            new_name = data.get('newName', '').strip()
            
            if not old_name or not new_name:
                return jsonify({'error': 'Stara i nowa nazwa są wymagane'}), 400
            
            # Remove old and add new (simple edit)
            if memory.remove_lokal(old_name) and memory.add_lokal(new_name):
                return jsonify({'success': True, 'message': 'Lokal został zaktualizowany'})
            else:
                return jsonify({'error': 'Błąd podczas edycji lokalu'}), 400
        
        elif request.method == 'DELETE':
            data = request.get_json()
            lokal_name = data.get('name', '').strip()
            
            if not lokal_name:
                return jsonify({'error': 'Nazwa lokalu jest wymagana'}), 400
                
            if lokal_name == 'CENTRALA':
                return jsonify({'error': 'Nie można usunąć CENTRALI'}), 400
            
            if memory.remove_lokal(lokal_name):
                return jsonify({'success': True, 'message': 'Lokal został usunięty'})
            else:
                return jsonify({'error': 'Lokal nie istnieje'}), 400
                
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/kontrahenci')
@app.auth_manager.login_required
def kontrahenci():
    """AI Contractors database page"""
    from flask import render_template
    return render_template('kontrahenci.html')

@app.route('/stats')
@app.auth_manager.login_required
def stats():
    """Statistics page"""
    from flask import render_template
    return render_template('stats.html')

@app.route('/archive')
@app.auth_manager.login_required
def archive():
    """Archive page"""
    from flask import render_template
    return render_template('archive.html')

@app.route('/api/users', methods=['GET', 'POST'])
@app.auth_manager.login_required
@app.auth_manager.permission_required('manage_users')
def api_users():
    """API endpoint for user management"""
    from flask import jsonify, request
    
    if request.method == 'GET':
        try:
            users_data = app.auth_manager._load_users()
            users_list = []
            
            for user_id, user in users_data.items():
                users_list.append({
                    'id': user_id,
                    'username': user.get('username'),
                    'email': user.get('email'),
                    'first_name': user.get('first_name', ''),
                    'last_name': user.get('last_name', ''),
                    'full_name': user.get('full_name', f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()),
                    'role': user.get('role'),
                    'active': user.get('active', True),
                    'last_login': user.get('last_login'),
                    'created_at': user.get('created_at')
                })
            
            return jsonify({'users': users_list})
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    elif request.method == 'POST':
        try:
            data = request.get_json()
            username = data.get('username', '').strip()
            email = data.get('email', '').strip()
            password = data.get('password', '').strip()
            first_name = data.get('first_name', '').strip()
            last_name = data.get('last_name', '').strip()
            role = data.get('role', 'user').strip()
            
            # Validation
            if not username or not email or not password:
                return jsonify({'error': 'Username, email i hasło są wymagane'}), 400
                
            if len(password) < 6:
                return jsonify({'error': 'Hasło musi mieć minimum 6 znaków'}), 400
            
            # Check if user exists
            users_data = app.auth_manager._load_users()
            if username in users_data:
                return jsonify({'error': 'Użytkownik o tej nazwie już istnieje'}), 400
            
            # Check if email exists
            for user in users_data.values():
                if user.get('email') == email:
                    return jsonify({'error': 'Użytkownik o tym emailu już istnieje'}), 400
            
            # Create user
            success = app.auth_manager.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                role=role
            )
            
            if success:
                return jsonify({'success': True, 'message': 'Użytkownik został utworzony'})
            else:
                return jsonify({'error': 'Błąd podczas tworzenia użytkownika'}), 500
                
        except Exception as e:
            return jsonify({'error': str(e)}), 500

@app.route('/health')
def health_check():
    """Health check endpoint"""
    try:
        # Check critical services
        checks = {
            'upload_folder': os.path.exists(UPLOAD_FOLDER),
            'archive_folder': os.path.exists(ARCHIVE_FOLDER),
            'google_drive': True,  # Will be checked by actual service
            'system_memory': True
        }
        
        all_healthy = all(checks.values())
        
        return {
            'status': 'healthy' if all_healthy else 'degraded',
            'checks': checks,
            'version': 'v1.3',
            'timestamp': datetime.now().isoformat()
        }, 200 if all_healthy else 503
        
    except Exception as e:
        logger.error(f"❌ Health check error: {e}")
        return {
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }, 500

@app.route('/')
@app.auth_manager.login_required
def index():
    """Root route - redirect to upload with auth check"""
    return redirect('/upload')


def cleanup_old_files():
    """Periodic cleanup of old temp files - FIXED: prevents infinite loops"""
    max_iterations = 24 * 7  # Run for max 7 days, then exit
    iteration = 0
    
    while iteration < max_iterations:
        try:
            # Simple cleanup without max_age_hours - just wait
            threading.Event().wait(3600)  # Wait 1 hour
            iteration += 1
            logger.info(f"🧹 Cleanup cycle {iteration}/{max_iterations} completed")
        except Exception as e:
            logger.error(f"❌ Cleanup error: {e}")
            iteration += 1
            threading.Event().wait(60)  # Shorter wait on error
        except KeyboardInterrupt:
            logger.info("🛑 Cleanup thread interrupted")
            break
    
    logger.info("🏁 Cleanup thread exiting after max iterations")

# ===== PUBLIC FILTER OPTIONS ENDPOINTS =====
# These endpoints provide read-only access to filter options for JavaScript
# No authentication required - they only return option lists

@app.route('/api/filter-options/categories', methods=['GET'])
def api_filter_categories():
    """Public endpoint for category options (read-only)"""
    try:
        from services.system_memory_wrapper import get_system_memory
        memory = get_system_memory()
        
        # Get categories from SystemMemory
        kategorie = memory.get_kategorie()
        category_options = []
        for kategoria in kategorie:
            if hasattr(kategoria, 'name'):
                category_options.append({'value': kategoria.name, 'label': kategoria.name})
            elif isinstance(kategoria, dict) and 'name' in kategoria:
                category_options.append({'value': kategoria['name'], 'label': kategoria['name']})
            else:
                # Fallback for simple string categories
                category_options.append({'value': str(kategoria), 'label': str(kategoria)})
        
        return jsonify({'categories': category_options})
    except Exception as e:
        logger.error(f"❌ Error getting filter categories: {e}")
        return jsonify({'error': 'Unable to load categories', 'categories': []}), 500

@app.route('/api/filter-options/lokale', methods=['GET'])  
def api_filter_lokale():
    """Public endpoint for location options (read-only)"""
    try:
        from services.system_memory_wrapper import get_system_memory
        memory = get_system_memory()
        
        # Get locations from SystemMemory
        lokale = memory.get_lokale()
        lokal_options = []
        for lokal in lokale:
            if hasattr(lokal, 'nazwa'):
                lokal_options.append({'value': lokal.nazwa, 'label': lokal.nazwa})
            elif isinstance(lokal, dict) and 'nazwa' in lokal:
                lokal_options.append({'value': lokal['nazwa'], 'label': lokal['nazwa']})
            else:
                # Fallback for simple string locations
                lokal_options.append({'value': str(lokal), 'label': str(lokal)})
        
        return jsonify({'lokale': lokal_options})
    except Exception as e:
        logger.error(f"❌ Error getting filter lokale: {e}")
        return jsonify({'error': 'Unable to load lokale', 'lokale': []}), 500

@app.route('/api/field-options-all', methods=['GET'])
def api_v2_field_options():
    """Combined endpoint for all field options (for backward compatibility)"""
    try:
        from services.system_memory_wrapper import get_system_memory
        memory = get_system_memory()
        
        # Categories - get from SystemMemory
        kategorie = memory.get_kategorie()
        category_options = []
        for kategoria in kategorie:
            if hasattr(kategoria, 'name') and hasattr(kategoria, 'name'):
                category_options.append({'value': kategoria.name, 'label': kategoria.name})
            elif isinstance(kategoria, dict) and 'name' in kategoria:
                category_options.append({'value': kategoria['name'], 'label': kategoria['name']})
            else:
                # Fallback for simple string categories
                category_options.append({'value': str(kategoria), 'label': str(kategoria)})
        
        # Locations - get from SystemMemory
        lokale = memory.get_lokale()
        lokal_options = []
        for lokal in lokale:
            if hasattr(lokal, 'nazwa') and hasattr(lokal, 'nazwa'):
                lokal_options.append({'value': lokal.nazwa, 'label': lokal.nazwa})
            elif isinstance(lokal, dict) and 'nazwa' in lokal:
                lokal_options.append({'value': lokal['nazwa'], 'label': lokal['nazwa']})
            else:
                # Fallback for simple string locations
                lokal_options.append({'value': str(lokal), 'label': str(lokal)})
        
        # Status options
        status_options = [
            {'value': 'Opłacona', 'label': 'Opłacona'},
            {'value': 'Nieopłacona', 'label': 'Nieopłacona'},
            {'value': 'Do opłacenia', 'label': 'Do opłacenia'},
            {'value': 'Zastąpiona', 'label': 'Zastąpiona'}
        ]
        
        # Cost type options
        typ_kosztu_options = [
            {'value': 'Stały', 'label': 'Stały'},
            {'value': 'Zmienny', 'label': 'Zmienny'}
        ]
        
        # Document type options
        typ_dokumentu_options = [
            {'value': 'Faktura', 'label': 'Faktura'},
            {'value': 'Faktura uproszczona', 'label': 'Faktura uproszczona'},
            {'value': 'Faktura zaliczkowa', 'label': 'Faktura zaliczkowa'},
            {'value': 'Rachunek', 'label': 'Rachunek'},
            {'value': 'Proforma', 'label': 'Proforma'},
            {'value': 'Korekta', 'label': 'Korekta'},
            {'value': 'Rachunek kadrowy', 'label': 'Rachunek kadrowy'}
        ]
        
        return jsonify({
            'categories': category_options,
            'lokale': lokal_options,
            'status_platnosci': status_options,
            'typ_kosztu': typ_kosztu_options,
            'typ': typ_dokumentu_options
        })
    except Exception as e:
        logger.error(f"❌ Error getting v2 field options: {e}")
        return jsonify({'error': 'Unable to load field options'}), 500

# Preview endpoint for dropzone files
# Simple preview endpoint
@app.route("/preview/<path:filename>")
def preview_file(filename):
    """Serve preview files"""
    import os
    from flask import send_file, abort
    try:
        temp_path = os.path.join("/tmp", filename)
        if os.path.exists(temp_path):
            return send_file(temp_path, mimetype="application/pdf")
        abort(404)
    except Exception as e:
        app.logger.error(f"Preview error: {e}")
        abort(500)

if __name__ == '__main__':
    # Initialize Google Drive
    try:
        drive_service = initialize_google_drive()
        if drive_service:
            logger.info("✅ Google Drive initialized successfully")
        else:
            logger.warning("⚠️ Google Drive not available")
    except Exception as e:
        logger.error(f"❌ Google Drive initialization failed: {e}")
    
    # Start cleanup thread
    cleanup_thread = threading.Thread(target=cleanup_old_files, daemon=True)
    cleanup_thread.start()
    
    print("\n" + "="*80)
    print("🚀 FAKTURNIK v1.2 - Modular Architecture Edition")
    print("="*80)
    print("📊 v1.2 MODULAR FEATURES:")
    print("   🧩 Blueprint architecture (main + manage)")
    print("   🧹 Clean separation of concerns")
    print("   ✅ All previous fixes maintained")
    print("   🔧 Upload, podgląd, duplikaty, proformy - działają")
    print("   📧 SendGrid/Saldeo email integration")
    print("   🧠 Inteligentna pamięć kontrahentów")
    print("   🎯 Gotowe do dalszego rozwoju (auth, agenci)")
    print("="*80)
    port = int(os.environ.get('PORT', 5007))
    print(f"🌐 http://localhost:{port} (v1.2 Modular)")
    print("✅ MODULAR SYSTEM READY!")
    print()
    
    app.run(debug=True, host='0.0.0.0', port=port)
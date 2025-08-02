"""
Auth Manager - Simple authentication system for Fakturnik
Created: 2025-07-23
Author: Claude
"""

import json
import os
import logging
from datetime import datetime, timedelta
from functools import wraps
from flask import session, g, redirect, url_for, flash, request
from werkzeug.security import generate_password_hash, check_password_hash

logger = logging.getLogger(__name__)

class AuthManager:
    """Simple authentication manager with JSON storage"""
    
    def __init__(self, app=None):
        self.app = app
        self.users_file = 'data/users.json'
        self._users_cache = None
        self._cache_timestamp = None
        self.cache_duration = 60  # Cache for 60 seconds
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize Flask app with auth hooks"""
        self.app = app
        app.before_request(self._load_current_user)
        app.context_processor(self._inject_user)
        
        # Create default admin if no users exist
        self._ensure_default_admin()
    
    def _ensure_default_admin(self):
        """Create default admin user if no users exist"""
        users = self._load_users()
        if not users:
            logger.info("🔑 Creating default admin user")
            self.create_user(
                username='admin',
                email='admin@fakturnik.local',
                password='admin123',  # Change on first login!
                first_name='Administrator',
                last_name='Systemu',
                role='admin'
            )
    
    def _load_users(self):
        """Load users from JSON file with caching"""
        # Check cache first
        if self._users_cache and self._cache_timestamp:
            if datetime.now() - self._cache_timestamp < timedelta(seconds=self.cache_duration):
                return self._users_cache
        
        # Load from file
        if not os.path.exists(self.users_file):
            logger.info(f"📁 Creating users file: {self.users_file}")
            self._save_users({})
            return {}
        
        try:
            with open(self.users_file, 'r', encoding='utf-8') as f:
                users = json.load(f)
                self._users_cache = users
                self._cache_timestamp = datetime.now()
                return users
        except Exception as e:
            logger.error(f"❌ Error loading users: {e}")
            return {}
    
    def _save_users(self, users):
        """Save users to JSON file"""
        try:
            os.makedirs(os.path.dirname(self.users_file), exist_ok=True)
            with open(self.users_file, 'w', encoding='utf-8') as f:
                json.dump(users, f, indent=2, ensure_ascii=False)
            
            # Update cache
            self._users_cache = users
            self._cache_timestamp = datetime.now()
            
            logger.info(f"✅ Saved {len(users)} users")
            return True
        except Exception as e:
            logger.error(f"❌ Error saving users: {e}")
            return False
    
    def create_user(self, username, email, password, first_name='', last_name='', role='user', permissions=None, **kwargs):
        """Create new user with full name and optional extra fields"""
        users = self._load_users()
        
        # Check if user exists
        if username in users:
            logger.warning(f"⚠️ User already exists: {username}")
            return False
        
        # Create user object
        user = {
            'id': username,  # Use username as ID for simplicity
            'username': username,
            'email': email,
            'first_name': first_name,
            'last_name': last_name,
            'full_name': f"{first_name} {last_name}".strip() or username,
            'password_hash': generate_password_hash(password, method='pbkdf2:sha256'),
            'role': role,
            'permissions': permissions or self._get_default_permissions(role),
            'created_at': datetime.now().isoformat(),
            'last_login': None,
            'active': True
        }
        
        # Add any extra fields (like agent_id, city, etc.)
        user.update(kwargs)
        
        users[username] = user
        
        if self._save_users(users):
            logger.info(f"✅ Created user: {username} ({role})")
            return True
        
        return False
    
    def _get_default_permissions(self, role):
        """Get default permissions for role"""
        permissions = {
            'admin': [
                # Faktury - wszystkie uprawnienia
                'view_all_invoices', 'view_own_invoices', 'add_invoices', 
                'edit_invoices', 'delete_invoices', 'verify_invoices',
                # Zarządzanie
                'manage_users', 'manage_categories', 'manage_locations',
                'view_settings', 'manage_settings', 'export_data',
                # Interfejs
                'view_sidebar_manage', 'view_sidebar_stats', 'view_sidebar_bilanse',
                'view_advanced_table', 'use_bulk_actions'
            ],
            'centrala': [
                # Faktury - rozszerzone
                'view_all_invoices', 'add_invoices', 'edit_invoices', 'verify_invoices',
                'export_data', 'view_advanced_table',
                # Interfejs
                'view_sidebar_stats', 'view_sidebar_bilanse'
            ],
            'agent': [
                # Faktury - tylko własne
                'view_own_invoices', 'add_invoices', 'edit_own_invoices',
                # Rozliczenia
                'view_own_bilanse'
            ],
            'user': [
                # Faktury - podstawowe
                'view_own_invoices', 'add_invoices', 'edit_own_invoices'
            ]
        }
        return permissions.get(role, [])
    
    def authenticate(self, username, password):
        """Authenticate user with username and password"""
        users = self._load_users()
        
        user = users.get(username)
        if not user:
            logger.warning(f"⚠️ Login failed - user not found: {username}")
            return None
        
        if not user.get('active', True):
            logger.warning(f"⚠️ Login failed - user inactive: {username}")
            return None
        
        if not check_password_hash(user['password_hash'], password):
            logger.warning(f"⚠️ Login failed - wrong password: {username}")
            return None
        
        # Update last login
        user['last_login'] = datetime.now().isoformat()
        users[username] = user
        self._save_users(users)
        
        logger.info(f"✅ User logged in: {username}")
        return user
    
    def login_user(self, user):
        """Log in user - save to session"""
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['full_name'] = user.get('full_name', user['username'])
        session['role'] = user['role']
        session['permissions'] = user.get('permissions', [])
        session.permanent = True  # Use permanent session
        
        # Set session lifetime
        self.app.permanent_session_lifetime = timedelta(hours=8)
    
    def logout_user(self):
        """Log out current user"""
        username = session.get('username', 'Unknown')
        session.clear()
        logger.info(f"👋 User logged out: {username}")
    
    def _load_current_user(self):
        """Load current user from session to g.user"""
        g.user = None
        
        user_id = session.get('user_id')
        if user_id:
            users = self._load_users()
            g.user = users.get(user_id)
    
    def _inject_user(self):
        """Inject user into template context"""
        return dict(current_user=g.get('user'))
    
    # Decorators
    def login_required(self, f):
        """Decorator: require login"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not g.get('user'):
                flash('Musisz być zalogowany aby zobaczyć tę stronę.', 'warning')
                return redirect(url_for('auth.login', next=request.url))
            return f(*args, **kwargs)
        return decorated_function
    
    def role_required(self, *roles):
        """Decorator: require specific role(s)"""
        def decorator(f):
            @wraps(f)
            def decorated_function(*args, **kwargs):
                if not g.get('user'):
                    flash('Musisz być zalogowany aby zobaczyć tę stronę.', 'warning')
                    return redirect(url_for('auth.login'))
                
                user_role = g.user.get('role', 'user')
                if user_role not in roles:
                    flash(f'Brak uprawnień. Wymagana rola: {", ".join(roles)}', 'danger')
                    return redirect(url_for('index'))
                
                return f(*args, **kwargs)
            return decorated_function
        return decorator
    
    def permission_required(self, permission):
        """Decorator: require specific permission"""
        def decorator(f):
            @wraps(f)
            def decorated_function(*args, **kwargs):
                if not g.get('user'):
                    flash('Musisz być zalogowany aby zobaczyć tę stronę.', 'warning')
                    return redirect(url_for('auth.login'))
                
                user_permissions = g.user.get('permissions', [])
                if permission not in user_permissions:
                    flash(f'Brak uprawnień: {permission}', 'danger')
                    return redirect(url_for('index'))
                
                return f(*args, **kwargs)
            return decorated_function
        return decorator
    
    def get_user(self, username):
        """Get user by username"""
        users = self._load_users()
        return users.get(username)
    
    def update_user(self, username, **kwargs):
        """Update user data"""
        users = self._load_users()
        
        if username not in users:
            return False
        
        user = users[username]
        
        # Update allowed fields
        allowed_fields = ['email', 'first_name', 'last_name', 'role', 'permissions', 'active']
        for field in allowed_fields:
            if field in kwargs:
                user[field] = kwargs[field]
        
        # Update password if provided
        if 'password' in kwargs:
            user['password_hash'] = generate_password_hash(kwargs['password'], method='pbkdf2:sha256')
        
        # Update full_name if name changed
        if 'first_name' in kwargs or 'last_name' in kwargs:
            first = user.get('first_name', '')
            last = user.get('last_name', '')
            user['full_name'] = f"{first} {last}".strip() or username
        
        users[username] = user
        return self._save_users(users)
    
    def list_users(self):
        """List all users (without passwords)"""
        users = self._load_users()
        
        # Remove sensitive data
        safe_users = []
        for username, user in users.items():
            safe_user = user.copy()
            safe_user.pop('password_hash', None)
            safe_users.append(safe_user)
        
        return safe_users
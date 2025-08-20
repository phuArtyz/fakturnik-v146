"""
Auth Manager - Database-driven authentication system for Fakturnik v2.0
Created: 2025-07-23, Updated: 2025-08-06
Author: Claude
"""

import json
import os
import logging
import sqlite3
from datetime import datetime, timedelta
from functools import wraps
from flask import session, g, redirect, url_for, flash, request
from werkzeug.security import generate_password_hash, check_password_hash
import string
import secrets

logger = logging.getLogger(__name__)

class AuthManager:
    """Database-driven authentication manager with SQLite storage"""
    
    def __init__(self, app=None):
        self.app = app
        self.db_path = 'data/fakturnik.db'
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
        """Load users from database with caching"""
        # Check cache first
        if self._users_cache and self._cache_timestamp:
            if datetime.now() - self._cache_timestamp < timedelta(seconds=self.cache_duration):
                return self._users_cache
        
        # Load from database
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row  # Access columns by name
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT username, email, password_hash, first_name, last_name, 
                       full_name, role, permissions, active, created_at, last_login,
                       agent_id, city, user_type
                FROM users 
                WHERE active = 1
            ''')
            
            rows = cursor.fetchall()
            conn.close()
            
            # Convert to dict format for compatibility
            users = {}
            for row in rows:
                username = row['username']
                users[username] = {
                    'id': username,
                    'username': row['username'],
                    'email': row['email'],
                    'password_hash': row['password_hash'],
                    'first_name': row['first_name'] or '',
                    'last_name': row['last_name'] or '',
                    'full_name': row['full_name'] or row['username'],
                    'role': row['role'],
                    'permissions': json.loads(row['permissions']) if row['permissions'] else [],
                    'active': bool(row['active']),
                    'created_at': row['created_at'],
                    'last_login': row['last_login'],
                    'agent_id': row['agent_id'],
                    'city': row['city'],
                    'user_type': row['user_type'] or 'centrala'
                }
            
            self._users_cache = users
            self._cache_timestamp = datetime.now()
            return users
            
        except Exception as e:
            logger.error(f"❌ Error loading users from database: {e}")
            return {}
    
    def _save_user(self, user_data):
        """Save single user to database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            permissions_json = json.dumps(user_data.get('permissions', []))
            
            cursor.execute('''
                INSERT OR REPLACE INTO users 
                (username, email, password_hash, first_name, last_name, full_name,
                 role, permissions, active, created_at, last_login, agent_id, city, user_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_data['username'],
                user_data['email'],
                user_data['password_hash'],
                user_data.get('first_name', ''),
                user_data.get('last_name', ''),
                user_data.get('full_name', user_data['username']),
                user_data['role'],
                permissions_json,
                1 if user_data.get('active', True) else 0,
                user_data.get('created_at', datetime.now().isoformat()),
                user_data.get('last_login'),
                user_data.get('agent_id'),
                user_data.get('city'),
                user_data.get('user_type', 'centrala')
            ))
            
            conn.commit()
            conn.close()
            
            # Clear cache to force reload
            self._users_cache = None
            self._cache_timestamp = None
            
            logger.info(f"✅ Saved user: {user_data['username']}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error saving user: {e}")
            return False
    
    def generate_random_password(self, length=8):
        """Generate secure random password"""
        alphabet = string.ascii_letters + string.digits
        password = ''.join(secrets.choice(alphabet) for _ in range(length))
        return password
    
    def create_user(self, username, email, password, first_name='', last_name='', role='user', permissions=None, user_type='centrala', **kwargs):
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
            'active': True,
            'user_type': user_type
        }
        
        # Add any extra fields (like agent_id, city, etc.)
        user.update(kwargs)
        
        if self._save_user(user):
            logger.info(f"✅ Created user: {username} ({role}, {user_type})")
            return True
        
        return False
    
    def _get_default_permissions(self, role):
        """Get default permissions for role - 4-tier RBAC system"""
        permissions = {
            'admin': [
                # Wszystkie uprawnienia systemu
                'view_all_invoices', 'view_own_invoices', 'add_invoices', 
                'edit_invoices', 'delete_invoices', 'verify_invoices',
                'manage_users', 'manage_categories', 'manage_locations',
                'view_settings', 'manage_settings', 'export_data',
                'view_sidebar_manage', 'view_sidebar_stats', 'view_sidebar_bilanse',
                'view_advanced_table', 'use_bulk_actions', 'view_dropzone',
                'access_admin_panel', 'manage_billing', 'view_all_reports'
            ],
            'manager': [
                # Zarządzanie zespołem ajentów i pełny dostęp do faktur
                'view_all_invoices', 'add_invoices', 'edit_invoices', 'verify_invoices',
                'export_data', 'view_advanced_table', 'use_bulk_actions',
                'view_sidebar_stats', 'view_sidebar_bilanse', 'view_dropzone',
                'manage_team_agents', 'view_team_reports', 'manage_locations'
            ],
            'agent': [
                # Dostęp do własnych lokali i faktur
                'view_own_invoices', 'add_invoices', 'edit_own_invoices',
                'view_own_bilanse', 'view_own_reports', 'export_own_data',
                'view_assigned_locations', 'upload_receipts'
            ],
            'viewer': [
                # Tylko odczyt przypisanych faktur
                'view_assigned_invoices', 'view_own_data', 'export_assigned_data'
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
        self._save_user(user)
        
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
        """Inject user and auth helpers into template context"""
        return dict(
            current_user=g.get('user'),
            user_has_permission=self.has_permission,
            user_role=self.get_user_role(),
            can_view_all_invoices=self.can_view_all_invoices(),
            can_manage_users=self.can_manage_users(),
            can_access_dropzone=self.can_access_dropzone()
        )
    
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
        
        return self._save_user(user)
    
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
    
    # Convenience role-specific decorators
    def admin_required(self, f):
        """Decorator: require admin role"""
        return self.role_required('admin')(f)
    
    def manager_required(self, f):
        """Decorator: require manager role or higher"""
        return self.role_required('admin', 'manager')(f)
    
    def agent_required(self, f):
        """Decorator: require agent role or higher"""
        return self.role_required('admin', 'manager', 'agent')(f)
    
    def viewer_required(self, f):
        """Decorator: require any authenticated user"""
        return self.role_required('admin', 'manager', 'agent', 'viewer')(f)
    
    # Permission-based helpers
    def can_view_all_invoices(self):
        """Check if current user can view all invoices"""
        if not g.get('user'):
            return False
        permissions = g.user.get('permissions', [])
        return 'view_all_invoices' in permissions
    
    def can_manage_users(self):
        """Check if current user can manage users"""
        if not g.get('user'):
            return False
        permissions = g.user.get('permissions', [])
        return 'manage_users' in permissions
    
    def can_access_dropzone(self):
        """Check if current user can access dropzone"""
        if not g.get('user'):
            return False
        permissions = g.user.get('permissions', [])
        return 'view_dropzone' in permissions
    
    def get_user_role(self):
        """Get current user's role"""
        if not g.get('user'):
            return None
        return g.user.get('role')
    
    def has_permission(self, permission):
        """Check if current user has specific permission"""
        if not g.get('user'):
            return False
        permissions = g.user.get('permissions', [])
        return permission in permissions
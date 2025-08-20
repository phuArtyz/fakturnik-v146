"""
Auth Routes - Login/Logout endpoints
Created: 2025-07-23
"""

import logging
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask import current_app

logger = logging.getLogger(__name__)

# Create auth blueprint
auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login page and handler"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        # Get auth manager from app
        auth = current_app.auth_manager
        
        # Authenticate user
        user = auth.authenticate(username, password)
        
        if user:
            # Login successful
            auth.login_user(user)
            flash(f'Witaj {username}!', 'success')
            
            # Redirect to next page or home
            next_page = request.args.get('next')
            if next_page and next_page.startswith('/'):
                return redirect(next_page)
            
            # Redirect agents to their dedicated dashboard
            if user.get('role') == 'agent':
                return redirect(url_for('main.agent_dashboard'))
            
            return redirect(url_for('main.dashboard'))
        else:
            # Login failed
            flash('Nieprawidłowa nazwa użytkownika lub hasło.', 'danger')
            logger.warning(f"❌ Failed login attempt for: {username}")
    
    return render_template('auth/login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Agent self-registration"""
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Basic validation
        if not email or not password:
            flash('Email i hasło są wymagane.', 'danger')
            return render_template('auth/register.html')
        
        if len(password) < 6:
            flash('Hasło musi mieć minimum 6 znaków.', 'danger')
            return render_template('auth/register.html')
        
        if password != confirm_password:
            flash('Hasła nie są identyczne.', 'danger')
            return render_template('auth/register.html')
        
        # Check if user already exists
        auth = current_app.auth_manager
        users = auth._load_users()
        if email in users or any(u.get('email') == email for u in users.values()):
            flash('Konto z tym emailem już istnieje.', 'danger')
            return render_template('auth/register.html')
        
        # Find agent in system_memory by email
        from services.system_memory import get_system_memory
        memory = get_system_memory()
        agents = memory.get_ajenci()
        
        matching_agent = None
        for agent in agents:
            if agent.get('email', '').lower() == email:
                matching_agent = agent
                break
        
        if not matching_agent:
            flash('Nie znaleziono ajenta z tym adresem email. Skontaktuj się z administratorem.', 'danger')
            return render_template('auth/register.html')
        
        # Create user account for agent
        username = f"{matching_agent['firstName'].lower()}.{matching_agent['lastName'].lower()}"
        
        # Ensure unique username
        counter = 1
        original_username = username
        while username in users:
            username = f"{original_username}{counter}"
            counter += 1
        
        success = auth.create_user(
            username=username,
            email=email,
            password=password,
            first_name=matching_agent['firstName'],
            last_name=matching_agent['lastName'],
            role='agent',
            agent_id=matching_agent['id'],  # Store agent_id for later reference
            city=matching_agent.get('city', '')
        )
        
        if success:
            # Auto-login the new agent and redirect to agent dashboard
            new_user = auth.get_user(username)
            if new_user:
                auth.login_user(new_user)
                flash(f'Konto zostało utworzone i zostałeś automatycznie zalogowany!', 'success')
                logger.info(f"✅ New agent account created and logged in: {username} (email: {email})")
                return redirect(url_for('main.agent_dashboard'))
            else:
                flash(f'Konto zostało utworzone! Możesz się teraz zalogować jako: {username}', 'success')
                logger.info(f"✅ New agent account created: {username} (email: {email})")
                return redirect(url_for('auth.login'))
        else:
            flash('Błąd podczas tworzenia konta. Spróbuj ponownie.', 'danger')
    
    return render_template('auth/register.html')

@auth_bp.route('/logout')
def logout():
    """Logout user"""
    auth = current_app.auth_manager
    auth.logout_user()
    
    flash('Zostałeś wylogowany.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/set-password/<token>', methods=['GET', 'POST'])
def set_password(token):
    """Set password from email link"""
    # TODO: Implement password reset token logic
    if request.method == 'POST':
        password = request.form.get('password')
        password_confirm = request.form.get('password_confirm')
        
        if password != password_confirm:
            flash('Hasła nie są identyczne.', 'danger')
        elif len(password) < 6:
            flash('Hasło musi mieć minimum 6 znaków.', 'danger')
        else:
            # TODO: Validate token and update password
            flash('Hasło zostało ustawione. Możesz się zalogować.', 'success')
            return redirect(url_for('auth.login'))
    
    return render_template('auth/set_password.html', token=token)
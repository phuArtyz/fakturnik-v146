#!/usr/bin/env python3
# 📊 Tabela Zaawansowana Blueprint
# Zaawansowana tabela z filtrami, custom widokami i Excel-style funkcjami

import logging
from flask import Blueprint, render_template, session

# Create blueprint
tabela_bp = Blueprint('tabela', __name__, url_prefix='/tabela')

logger = logging.getLogger(__name__)

def get_current_user():
    """Pobiera informacje o aktualnym użytkowniku z sesji"""
    return {
        'id': session.get('user_id', 1),
        'role': session.get('role', 'admin'),
        'ajent_id': session.get('ajent_id'),
        'username': session.get('username', 'demo_admin'),
        'permissions': session.get('permissions', [])
    }

@tabela_bp.route('/')
def index():
    """📊 Główna strona zaawansowanej tabeli"""
    try:
        # Check if user is logged in
        if not session.get('user_id'):
            from flask import redirect, url_for
            return redirect(url_for('auth.login'))
            
        user = get_current_user()
        
        logger.info(f"📊 Zaawansowana tabela - user: {user['username']}, role: {user['role']}")
        
        return render_template('tabela_zaawansowana.html', 
                             current_user=user,
                             page_title="📊 Tabela zaawansowana")
        
    except Exception as e:
        logger.error(f"❌ Error loading advanced table: {e}")
        return f"Błąd ładowania tabeli: {e}", 500

@tabela_bp.route('/help')
def help_page():
    """❓ Strona pomocy dla zaawansowanej tabeli"""
    return render_template('tabela_help.html',
                         page_title="❓ Pomoc - Tabela zaawansowana")
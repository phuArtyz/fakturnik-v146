#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fakturnik 2.0 - Production Configuration Settings
Clean, centralized configuration management for production deployment

Version: 2.0
Created: 20 lipca 2025
Production Environment
"""

import os
from pathlib import Path
from werkzeug.security import generate_password_hash

# Production base paths - adjusted for server deployment
BASE_DIR = Path('/opt/faktury-app')
DATA_DIR = BASE_DIR / 'data'
UPLOADS_DIR = BASE_DIR / 'uploads'
ARCHIVE_DIR = BASE_DIR / 'archive'

# Legacy path constants for backwards compatibility
ARCHIVE_FOLDER = str(ARCHIVE_DIR)
UPLOADS_FOLDER = str(UPLOADS_DIR)
UPLOAD_FOLDER = str(UPLOADS_DIR)
PAYROLL_BANK_ACCOUNTS_FILE = str(DATA_DIR / 'bank_accounts.json')

# Business configuration
BUSINESS_CONFIG = {
    'company_name': 'Artyz',
    'default_currency': 'PLN'
}

# Production users - these should be changed after deployment
DEFAULT_USERS = {
    'admin': {
        'password_hash': generate_password_hash('admin123', method='pbkdf2:sha256'),
        'role': 'admin'
    }
}

USER_ROLES = ['admin', 'sekretariat', 'agent']

# File extensions
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'heic'}

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
UPLOADS_DIR.mkdir(exist_ok=True)
ARCHIVE_DIR.mkdir(exist_ok=True)

# Google Cloud Configuration - production paths
GOOGLE_CLOUD_CONFIG = {
    'project_id': 'faktury-system',
    'location': 'us',
    'processor_id': '7d3f1227eed61b84',
    'credentials_file': BASE_DIR / 'faktury-system-credentials.json'
}

# Legacy compatibility for v1 services
GOOGLE_PROJECT_ID = 'faktury-system'
GOOGLE_LOCATION = 'us'
GOOGLE_PROCESSOR_ID = '7d3f1227eed61b84'
GOOGLE_CREDENTIALS_PATH = str(BASE_DIR / 'faktury-system-credentials.json')
WORKSPACE_CREDENTIALS_PATH = str(BASE_DIR / 'workspace-credentials.json')

# Google Workspace Configuration  
GOOGLE_WORKSPACE_CONFIG = {
    'spreadsheet_id': '1DWhiwdK9DpfHvTMohf6FpazLCy7RYhJagxzqAFt0CxE',
    'drive_folder_id': '1Q8AFqUy2KL4P-w9bAn-d7kUtZ-LuQsIM',
    'credentials_file': BASE_DIR / 'workspace-credentials.json'
}

# Google API Scopes
GOOGLE_SHEETS_SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]

# Legacy compatibility for v1 services
SPREADSHEET_ID = '1DWhiwdK9DpfHvTMohf6FpazLCy7RYhJagxzqAFt0CxE'
GOOGLE_DRIVE_FOLDER_ID = '1Q8AFqUy2KL4P-w9bAn-d7kUtZ-LuQsIM'

# SendGrid/Email Configuration - uses environment variables in production
EMAIL_CONFIG = {
    'sendgrid_api_key': os.getenv('SENDGRID_API_KEY', 'your-sendgrid-key'),
    'from_email': 'auto@artyz.pl',
    'saldeo_email': 'artyz_edpro@dok.saldeo.pl',
    'saldeo_pin': '1707'
}

# Legacy compatibility for email service
SENDGRID_API_KEY = EMAIL_CONFIG['sendgrid_api_key']
SENDGRID_FROM_EMAIL = EMAIL_CONFIG['from_email']
SENDGRID_FROM_NAME = 'Artyz System'
SALDEO_EMAIL = EMAIL_CONFIG['saldeo_email'] 
SALDEO_PIN = EMAIL_CONFIG['saldeo_pin']

# OpenAI Configuration - uses environment variables in production
OPENAI_CONFIG = {
    'api_key': os.getenv('OPENAI_API_KEY', 'your-openai-key'),
    'model': 'gpt-4',
    'max_tokens': 500
}

# Currency Configuration
CURRENCY_CONFIG = {
    'supported': ['PLN', 'USD', 'EUR'],
    'default': 'PLN',
    'api_url': 'https://api.nbp.pl/api/exchangerates/rates/a',
    'cache_duration': 3600  # 1 hour
}

# Legacy compatibility
SUPPORTED_CURRENCIES = ['PLN', 'USD', 'EUR']

# Business Data (Dynamic from system_memory)
BUSINESS_CONFIG = {
    'lokale': [
        'CENTRALA',
        'Warszawa - Tarnowiecka 13',
        'Warszawa - Bacha 2',
        'Kraków - Pachońskiego 9',
        'Kraków - Os. Złotej Jesieni 7',
        'Poznań - Langiewicza 23',
        'Poznań - Piękna 51',
        'Poznań - Serbska 11',
        'Szczecin - Felczaka 20',
        'Szczecin - Miodowa 191',
        'Szczecin - Mieszka I 62',
        'Szczecin - Wierzyńskiego 7a'
    ],
    'kategorie': [
        'Wyposażenie',
        'Czynsz franczyza',
        'Media',
        'Koszty centrala',
        'Wynagrodzenia',
        'Instrumenty',
        'Akcesoria muzyczne',
        'Instrumenty rytmika',
        'ZUS, PIT'
    ],
    'status_platnosci': [
        'Opłacona',
        'Nieopłacona',
        'Częściowo opłacona',
        'Przeterminowana'
    ],
    'typ_kosztu': [
        'Koszty własne',
        'Koszty franczyzodawcy'
    ],
    'typ_dokumentu': [
        'Faktura',
        'Rachunek',
        'Proforma',
        'Korekta',
        'Rachunek kadrowy'
    ]
}

# User Roles Configuration
USER_ROLES = {
    'admin': {
        'name': 'Administrator',
        'permissions': ['all']
    },
    'sekretariat': {
        'name': 'Sekretariat',
        'permissions': ['upload_invoices', 'manage_contractors', 'view_stats']
    },
    'agent': {
        'name': 'Agent',
        'permissions': ['view_own_data', 'view_own_reports']
    }
}

# Production Users (should be changed after deployment)
def get_default_users():
    return [
        {
            'id': 1,
            'username': 'admin',
            'email': 'admin@artyz.pl',
            'password_hash': generate_password_hash('admin123', method='pbkdf2:sha256'),
            'role': 'admin',
            'active': True
        },
        {
            'id': 2,
            'username': 'sekretariat',
            'email': 'sekretariat@artyz.pl', 
            'password_hash': generate_password_hash('sekret123', method='pbkdf2:sha256'),
            'role': 'sekretariat',
            'active': True
        }
    ]

DEFAULT_USERS = get_default_users()

def get_system_memory_path():
    """Get path to system memory file"""
    return DATA_DIR / 'system_memory.json'

def get_upload_path():
    """Get upload directory path"""
    return UPLOADS_DIR

def get_archive_path():
    """Get archive directory path"""
    return ARCHIVE_DIR

# More legacy compatibility for v1 services
LOKALE = BUSINESS_CONFIG['lokale']
KATEGORIE = BUSINESS_CONFIG['kategorie'] 
STATUS_PLATNOSCI_OPTIONS = BUSINESS_CONFIG['status_platnosci']
TYP_KOSZTU_OPTIONS = BUSINESS_CONFIG['typ_kosztu']
TYP_DOKUMENTU_OPTIONS = BUSINESS_CONFIG['typ_dokumentu']

# Currency service compatibility
NBP_API_URL = CURRENCY_CONFIG['api_url']
CURRENCY_CACHE_FILE = str(DATA_DIR / 'currency_cache.json')
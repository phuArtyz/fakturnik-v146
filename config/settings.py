# config/settings.py
import os
from dotenv import load_dotenv

# Załaduj zmienne środowiskowe
load_dotenv()

# ==================== PODSTAWOWA KONFIGURACJA ====================
UPLOAD_FOLDER = 'uploads'
ARCHIVE_FOLDER = 'archive'
ALLOWED_EXTENSIONS = {'pdf', 'zip'}
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
MAX_SINGLE_FILE_SIZE = 50 * 1024 * 1024  # 50MB

# ==================== API KEYS ====================
# 🔐 BEZPIECZNE - pobierane z .env file
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')

if not OPENAI_API_KEY:
    print("⚠️ UWAGA: Brak OPENAI_API_KEY w .env file!")
    print("🔧 Ustaw w pliku .env: OPENAI_API_KEY=sk-proj-...")

# ==================== GOOGLE CONFIGURATION ====================
GOOGLE_PROJECT_ID = 'faktury-system'  # Projekt z procesorem
GOOGLE_LOCATION = 'us'
GOOGLE_PROCESSOR_ID = '7d3f1227eed61b84'  # Invoice Parser - działający OCR
# Użyj ścieżki absolutnej jeśli jesteśmy na serwerze, względnej lokalnie
if os.path.exists('/opt/faktury-app/workspace-credentials.json'):
    GOOGLE_CREDENTIALS_PATH = '/opt/faktury-app/workspace-credentials.json'
else:
    # Dla development/lokalnie
    GOOGLE_CREDENTIALS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'workspace-credentials.json')
GOOGLE_DRIVE_FOLDER_ID = '1Q8AFqUy2KL4P-w9bAn-d7kUtZ-LuQsIM'  # Folder 'Faktury kosztowe Artyz' w dysku Fakturnik
SPREADSHEET_ID = '1DWhiwdK9DpfHvTMohf6FpazLCy7RYhJagxzqAFt0CxE'

# ==================== DROPZONE WORKFLOW FOLDERS ====================
# Folder structure: workflow/inbox → processing → processed/errors  
# POPRAWIONE FOLDER IDs - zgodne z rzeczywistą strukturą Google Drive
WORKFLOW_INBOX_FOLDER_ID = '1sO2LeAZfZUUSvXH18JXk_0tbZBXc1_xx'        # inbox
WORKFLOW_PROCESSING_FOLDER_ID = '15Bptbmk-5-oqbdcKonM944pCu4teGiP0'    # processing
WORKFLOW_PROCESSED_FOLDER_ID = '1gfY8K_t7ZSgmIJWahhXa5j2hTty3-HQD'     # processed (backup)
WORKFLOW_TARGET_FOLDER_ID = '1Q8AFqUy2KL4P-w9bAn-d7kUtZ-LuQsIM'        # Main invoices folder - TO VERIFY
WORKFLOW_ERRORS_FOLDER_ID = '1pdmC14SffHzC6lSS8-WYVRa_FeA4YPX7'        # errors

# GOOGLE SCOPES
GOOGLE_DRIVE_SCOPES = [
    'https://www.googleapis.com/auth/drive.file',
    'https://www.googleapis.com/auth/drive'
]
GOOGLE_SHEETS_SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

# ==================== WALUTY ====================
SUPPORTED_CURRENCIES = ['PLN', 'USD', 'EUR']
NBP_API_URL = 'https://api.nbp.pl/api/exchangerates/rates/A'
# Local vs production cache file paths
if os.path.exists('/opt/faktury-app/'):
    CURRENCY_CACHE_FILE = '/opt/faktury-app/currency_cache.json'
else:
    CURRENCY_CACHE_FILE = 'currency_cache.json'  # Local development

# ==================== BUSINESS DATA ====================
# v1.10: Dynamiczne listy z pamięci systemu
try:
    import sys
    import os
    # Dodaj ścieżkę do głównego katalogu aplikacji
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    from services.system_memory import get_system_memory
    print("🎯 Settings: Próba załadowania SystemMemory...")
    _memory = get_system_memory()
    LOKALE = _memory.get_lokale()
    KATEGORIE = _memory.get_kategorie()
    TYP_KOSZTU_OPTIONS = _memory.memory["business_data"]["typy_kosztow"]
    STATUS_PLATNOSCI_OPTIONS = _memory.memory["business_data"]["statusy_platnosci"]
    TYP_DOKUMENTU_OPTIONS = _memory.memory["business_data"]["typy_dokumentow"]
    print(f"✅ Settings: SystemMemory załadowany - {len(KATEGORIE)} kategorii")
except Exception as e:
    # Fallback do hardcoded wartości jeśli system_memory nie działa
    import traceback
    print(f"⚠️ Settings: Nie mogę załadować SystemMemory: {e}")
    print(f"🔍 Traceback:\n{traceback.format_exc()}")
    print("🔄 Używam hardcoded wartości...")
    LOKALE = [
        'CENTRALA',
        'Bydgoszcz, Huzarska 6a',
        'Bydgoszcz, Fordońska 199',
        'Katowice, Czerwińskiego 6',
        'Łódź, Wieniawskiego 40',
        'Łódź, Krzemieniecka 2',
        'Zgierz, Łódzka 13',
        'Poznań, Langiewicza 23',
        'Poznań, Piękna 51',
        'Poznań, Serbska 11',
        'Szczecin, Felczaka 20',
        'Szczecin, Miodowa 191',
        'Szczecin, Mieszka I 62',
        'Szczecin, Wierzyńskiego 7a',
        'Warszawa, Tarnowiecka 13',
        'Warszawa, Bacha 2',
        'Legionowo, Kościuszki 114',
        'Kraków, Pachońskiego 9',
        'Kraków, Os. Złotej Jesieni 7',
        'Gdańsk, Chrobrego 76',
        'Radom, Kazimierza Kelles-Krauza 34C',
        'Częstochowa, Obrońców Poczty Gdańskiej 8',
        'Zabrze, Wolności 197'
    ]
    
    KATEGORIE = [
        'Wyposażenie',
        'Czynsz franczyza',
        'Media',
        'Koszty centrala',
        'Wynagrodzenia',
        'Instrumenty',
        'Akcesoria muzyczne',
        'Instrumenty rytmika',
        'ZUS',
        'PIT'
    ]
    
    TYP_DOKUMENTU_OPTIONS = ['Faktura', 'Proforma', 'Korekta', 'Rachunek']
    TYP_KOSZTU_OPTIONS = ['Stały', 'Zmienny']
    STATUS_PLATNOSCI_OPTIONS = ['Nieopłacona', 'Opłacona', 'Częściowo opłacona', 'Anulowana']

# ==================== PLIKI ====================
PAYROLL_BANK_ACCOUNTS_FILE = '/opt/faktury-app/bank_accounts.json'

# ==================== SENDGRID CONFIGURATION ====================
# SendGrid Email Service for Saldeo Integration
# 🔐 BEZPIECZNE - pobierane z .env file
SENDGRID_API_KEY = os.getenv('SENDGRID_API_KEY', '')
SENDGRID_FROM_EMAIL = 'auto@artyz.pl'
SENDGRID_FROM_NAME = 'Fakturnik Artyz'

if not SENDGRID_API_KEY:
    print("⚠️ UWAGA: Brak SENDGRID_API_KEY w .env file!")

# Saldeo Configuration
SALDEO_EMAIL = 'artyz_edpro@dok.saldeo.pl'
SALDEO_PIN = '1707'

# Wymuś odświeżenie list po zmianach
def reload_business_data():
    """Odświeża listy biznesowe z SystemMemory"""
    try:
        from services.system_memory import get_system_memory
        _memory = get_system_memory()
        global LOKALE, KATEGORIE, TYP_KOSZTU_OPTIONS, STATUS_PLATNOSCI_OPTIONS, TYP_DOKUMENTU_OPTIONS
        LOKALE = _memory.get_lokale()
        KATEGORIE = _memory.get_kategorie()
        TYP_KOSZTU_OPTIONS = _memory.memory["business_data"]["typy_kosztow"]
        STATUS_PLATNOSCI_OPTIONS = _memory.memory["business_data"]["statusy_platnosci"]
        TYP_DOKUMENTU_OPTIONS = _memory.memory["business_data"]["typy_dokumentow"]
        return True
    except Exception as e:
        print(f"⚠️ Reload business data failed: {e}")
        return False

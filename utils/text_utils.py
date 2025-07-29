# utils/text_utils.py
import re
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# ==================== NIP CLEANING (🔧 FIX) ====================

def clean_nip(nip_text):
    """🔧 FIXED - Czyści NIP z myślników, spacji i innych znaków"""
    if not nip_text:
        return 'Do uzupełnienia'
    
    # Usuń wszystko oprócz cyfr
    clean_nip = re.sub(r'[^0-9]', '', str(nip_text))
    
    # Sprawdź długość
    if len(clean_nip) == 10 and clean_nip.isdigit():
        logger.info(f"✅ NIP cleaned: '{nip_text}' → '{clean_nip}'")
        return clean_nip
    
    logger.warning(f"⚠️ Nieprawidłowy NIP: '{nip_text}' → '{clean_nip}' (długość: {len(clean_nip)})")
    return 'Do uzupełnienia'

# ==================== NUMER FAKTURY (🔧 FIX) ====================

def extract_invoice_number(text):
    """🔧 FIXED - Lepsze rozpoznawanie numerów faktur"""
    patterns = [
        # PRO FORMA nr 018/2025/06
        r'PRO\s*FORMA\s*nr[\s:]*([0-9\/\-\.]+)',
        r'PROFORMA\s*nr[\s:]*([0-9\/\-\.]+)',
        
        # Faktury VAT
        r'FAKTURA\s*VAT\s*nr[\s:]*([0-9\/\-\.]+)',
        r'FAKTURA\s*nr[\s:]*([0-9\/\-\.]+)',
        
        # Korekty
        r'KOREKTA\s*nr[\s:]*([0-9\/\-\.]+)',
        
        # Ogólne wzorce
        r'(?:Nr|Numer)[\s:]*([0-9\/\-\.]{3,})',
        r'([0-9]{1,4}\/[0-9]{4}\/[0-9]{2})',  # 018/2025/06
        r'([0-9]{1,4}\/[0-9]{4})',            # 018/2025
        r'([0-9]{1,4}\-[0-9]{4}\-[0-9]{2})'   # 018-2025-06
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            invoice_num = match.group(1).strip()
            logger.info(f"✅ Znaleziono numer faktury: '{invoice_num}'")
            return invoice_num
    
    logger.warning("⚠️ Nie znaleziono numeru faktury")
    return 'Do uzupełnienia'

# ==================== NUMER KONTA ====================

def extract_bank_account_number(text):
    """Wyciąga numer konta bankowego"""
    try:
        logger.info("🏦 Szukam numeru konta bankowego...")
        
        # METODA 1: Polski IBAN (PL + 24 cyfry)
        iban_pattern = r'PL\s*(\d{2})\s*(\d{4})\s*(\d{4})\s*(\d{4})\s*(\d{4})\s*(\d{4})\s*(\d{4})'
        iban_match = re.search(iban_pattern, text.replace(' ', '').replace('-', ''))
        
        if iban_match:
            full_iban = 'PL' + ''.join(iban_match.groups())
            logger.info(f"✅ Znaleziono IBAN: {full_iban}")
            return full_iban
        
        # METODA 2: Polskiego formatu konta (26 cyfr bez PL)
        polish_pattern = r'(\d{2})\s+(\d{4})\s+(\d{4})\s+(\d{4})\s+(\d{4})\s+(\d{4})\s+(\d{4})'
        polish_match = re.search(polish_pattern, text)
        if polish_match:
            account_digits = ''.join(polish_match.groups())
            if len(account_digits) == 26:
                polish_account = 'PL' + account_digits
                logger.info(f"✅ Znaleziono polskie konto: {polish_account}")
                return polish_account

        logger.warning("⚠️ Nie znaleziono numeru konta")
        return None
        
    except Exception as e:
        logger.error(f"❌ Błąd szukania konta: {str(e)}")
        return None

# ==================== INTELIGENTNY SYSTEM KONTRAHENTÓW 🆕 ====================

def create_kontrahent_key(nip, kontrahent_name):
    """🆕 Tworzy unikalny klucz dla kontrahenta na podstawie NIP lub nazwy"""
    try:
        # PRIORYTET 1: NIP jeśli istnieje i nie jest placeholder
        if nip and nip not in ['Do uzupełnienia', 'Nie rozpoznano', '']:
            if nip == 'FOREIGN':
                # Dla zagranicznych firm: foreign_nazwa
                safe_name = re.sub(r'[^a-zA-Z0-9]', '_', kontrahent_name.lower())[:30]
                return f"foreign_{safe_name}"
            elif len(nip) == 10 and nip.isdigit():
                # Polski NIP: nip_1234567890
                return f"nip_{nip}"
        
        # PRIORYTET 2: Nazwa kontrahenta jeśli brak NIP
        if kontrahent_name and kontrahent_name not in ['Do uzupełnienia', 'Nie rozpoznano', '']:
            safe_name = re.sub(r'[^a-zA-Z0-9]', '_', kontrahent_name.lower())[:30]
            return f"company_{safe_name}"
        
        logger.warning(f"⚠️ Nie można stworzyć klucza dla NIP: '{nip}', Kontrahent: '{kontrahent_name}'")
        return None
        
    except Exception as e:
        logger.error(f"❌ Błąd create_kontrahent_key: {e}")
        return None

def load_kontrahenci_baza():
    """🆕 Ładuje bazę kontrahentów z pliku JSON"""
    import json
    import os
    
    # Dynamic path - production vs local
    if os.path.exists('/opt/faktury-app/'):
        baza_file = '/opt/faktury-app/kontrahenci_baza.json'
    else:
        baza_file = 'data/kontrahenci_baza.json'
    
    try:
        if os.path.exists(baza_file):
            with open(baza_file, 'r', encoding='utf-8') as f:
                baza = json.load(f)
            logger.info(f"📚 Załadowano bazę kontrahentów: {len(baza)} wpisów")
            return baza
        else:
            logger.info(f"📚 Brak pliku bazy kontrahentów - tworzę pusty")
            return {}
    except Exception as e:
        logger.error(f"❌ Błąd ładowania bazy kontrahentów: {e}")
        return {}

def save_kontrahenci_baza(baza):
    """🆕 Zapisuje bazę kontrahentów do pliku JSON"""
    import json
    import os
    
    # Dynamic path - production vs local
    if os.path.exists('/opt/faktury-app/'):
        baza_file = '/opt/faktury-app/kontrahenci_baza.json'
    else:
        baza_file = 'data/kontrahenci_baza.json'
    
    try:
        # Backup jeśli plik istnieje
        if os.path.exists(baza_file):
            backup_file = f'{baza_file}.backup'
            import shutil
            shutil.copy2(baza_file, backup_file)
        
        with open(baza_file, 'w', encoding='utf-8') as f:
            json.dump(baza, f, ensure_ascii=False, indent=2)
        
        logger.info(f"📚 Zapisano bazę kontrahentów: {len(baza)} wpisów")
        return True
    except Exception as e:
        logger.error(f"❌ Błąd zapisu bazy kontrahentów: {e}")
        return False

def get_kontrahent_suggestions(nip, kontrahent_name):
    """🆕 Pobiera sugestie dla kontrahenta na podstawie NIP lub nazwy"""
    try:
        kontrahent_key = create_kontrahent_key(nip, kontrahent_name)
        if not kontrahent_key:
            logger.info(f"📚 Nie można stworzyć klucza - brak sugestii")
            return None
        
        baza = load_kontrahenci_baza()
        
        # Sprawdź bezpośrednie dopasowanie
        if kontrahent_key in baza:
            suggestion = baza[kontrahent_key]
            logger.info(f"💡 Znaleziono sugestie dla '{kontrahent_name}' (klucz: {kontrahent_key}):")
            logger.info(f"    Lokal: {suggestion.get('lokal')}")
            logger.info(f"    Kategoria: {suggestion.get('kategoria')}")
            logger.info(f"    Status płatności: {suggestion.get('status_platnosci')}")
            return {
                'lokal': suggestion.get('lokal'),
                'kategoria': suggestion.get('kategoria'),
                'status_platnosci': suggestion.get('status_platnosci'),
                'found_key': kontrahent_key,
                'last_used': suggestion.get('last_used')
            }
        
        logger.info(f"📚 Brak sugestii dla kontrahenta: '{kontrahent_name}' (klucz: {kontrahent_key})")
        return None
        
    except Exception as e:
        logger.error(f"❌ Błąd get_kontrahent_suggestions: {e}")
        return None

def save_kontrahent_learning(nip, kontrahent_name, lokal, kategoria, status_platnosci):
    """🆕 Zapisuje przypisanie kontrahenta - system się uczy!"""
    try:
        kontrahent_key = create_kontrahent_key(nip, kontrahent_name)
        if not kontrahent_key:
            logger.warning(f"⚠️ Nie można stworzyć klucza - pomijam learning")
            return False
        
        baza = load_kontrahenci_baza()
        
        # Dodaj/zaktualizuj w bazie
        baza[kontrahent_key] = {
            'lokal': lokal,
            'kategoria': kategoria,
            'status_platnosci': status_platnosci,
            'kontrahent': kontrahent_name,  # Zachowaj oryginalną nazwę
            'nip': nip if nip not in ['Do uzupełnienia', 'Nie rozpoznano', ''] else None,
            'last_used': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'count': baza.get(kontrahent_key, {}).get('count', 0) + 1  # Licznik użyć
        }
        
        # Zapisz bazę
        if save_kontrahenci_baza(baza):
            logger.info(f"🤖 SYSTEM UCZĄCY SIĘ: Zapamiętałem '{kontrahent_name}'")
            logger.info(f"    Klucz: {kontrahent_key}")
            logger.info(f"    Lokal: {lokal}")
            logger.info(f"    Kategoria: {kategoria}")
            logger.info(f"    Status: {status_platnosci}")
            logger.info(f"    Użyto już: {baza[kontrahent_key]['count']} razy")
            return True
        else:
            return False
        
    except Exception as e:
        logger.error(f"❌ Błąd save_kontrahent_learning: {e}")
        return False

def get_baza_kontrahentow_stats():
    """🆕 Zwraca statystyki bazy kontrahentów"""
    try:
        baza = load_kontrahenci_baza()
        
        if not baza:
            return {'total': 0, 'by_type': {}, 'most_used': []}
        
        # Statystyki według typu klucza
        by_type = {'nip': 0, 'foreign': 0, 'company': 0}
        most_used = []
        
        for key, data in baza.items():
            if key.startswith('nip_'):
                by_type['nip'] += 1
            elif key.startswith('foreign_'):
                by_type['foreign'] += 1
            elif key.startswith('company_'):
                by_type['company'] += 1
            
            most_used.append({
                'kontrahent': data.get('kontrahent', key),
                'count': data.get('count', 1),
                'last_used': data.get('last_used'),
                'lokal': data.get('lokal'),
                'kategoria': data.get('kategoria')
            })
        
        # Sortuj po najczęściej używanych
        most_used.sort(key=lambda x: x['count'], reverse=True)
        
        return {
            'total': len(baza),
            'by_type': by_type,
            'most_used': most_used[:10]  # Top 10
        }
        
    except Exception as e:
        logger.error(f"❌ Błąd get_baza_kontrahentow_stats: {e}")
        return {'total': 0, 'by_type': {}, 'most_used': []}

def get_all_kontrahenci():
    """🆕 Zwraca listę wszystkich kontrahentów z pełnymi danymi do zarządzania"""
    try:
        baza = load_kontrahenci_baza()
        
        if not baza:
            return []
        
        # Przekształć bazę na listę z kluczami
        kontrahenci_list = []
        for key, data in baza.items():
            kontrahent_item = {
                'key': key,
                'kontrahent': data.get('kontrahent', 'Nieznany'),
                'nip': data.get('nip') or 'Brak',
                'lokal': data.get('lokal', 'Nieznany'),
                'kategoria': data.get('kategoria', 'Nieznana'),
                'status_platnosci': data.get('status_platnosci', 'Nieznany'),
                'count': data.get('count', 1),
                'last_used': data.get('last_used', 'Nieznana'),
                'type': 'NIP' if key.startswith('nip_') else ('Zagraniczna' if key.startswith('foreign_') else 'Firma')
            }
            kontrahenci_list.append(kontrahent_item)
        
        # Sortuj po nazwie kontrahenta
        kontrahenci_list.sort(key=lambda x: x['kontrahent'].lower())
        
        logger.info(f"📋 Pobrano listę {len(kontrahenci_list)} kontrahentów")
        return kontrahenci_list
        
    except Exception as e:
        logger.error(f"❌ Błąd get_all_kontrahenci: {e}")
        return []

def delete_kontrahent_by_key(kontrahent_key):
    """🆕 Usuwa kontrahenta z bazy na podstawie klucza"""
    try:
        baza = load_kontrahenci_baza()
        
        if kontrahent_key not in baza:
            logger.warning(f"⚠️ Kontrahent o kluczu '{kontrahent_key}' nie istnieje")
            return False
        
        # Zapisz dane przed usunięciem (dla loga)
        deleted_data = baza[kontrahent_key]
        kontrahent_name = deleted_data.get('kontrahent', kontrahent_key)
        
        # Usuń z bazy
        del baza[kontrahent_key]
        
        # Zapisz bazę
        if save_kontrahenci_baza(baza):
            logger.info(f"🗑️ Usunięto kontrahenta: '{kontrahent_name}' (klucz: {kontrahent_key})")
            return True
        else:
            logger.error(f"❌ Błąd zapisu po usunięciu kontrahenta: {kontrahent_key}")
            return False
        
    except Exception as e:
        logger.error(f"❌ Błąd delete_kontrahent_by_key: {e}")
        return False

def edit_kontrahent_data(kontrahent_key, new_lokal, new_kategoria, new_status_platnosci):
    """🆕 Edytuje dane kontrahenta w bazie"""
    try:
        baza = load_kontrahenci_baza()
        
        if kontrahent_key not in baza:
            logger.warning(f"⚠️ Kontrahent o kluczu '{kontrahent_key}' nie istnieje")
            return False
        
        # Pobierz obecne dane
        current_data = baza[kontrahent_key]
        kontrahent_name = current_data.get('kontrahent', kontrahent_key)
        
        # Zaktualizuj dane
        baza[kontrahent_key].update({
            'lokal': new_lokal,
            'kategoria': new_kategoria,
            'status_platnosci': new_status_platnosci,
            'last_modified': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            # Zachowaj inne pola
            'kontrahent': current_data.get('kontrahent'),
            'nip': current_data.get('nip'),
            'count': current_data.get('count', 1),
            'last_used': current_data.get('last_used')
        })
        
        # Zapisz bazę
        if save_kontrahenci_baza(baza):
            logger.info(f"✏️ Zaktualizowano kontrahenta: '{kontrahent_name}'")
            logger.info(f"    Nowy lokal: {new_lokal}")
            logger.info(f"    Nowa kategoria: {new_kategoria}")
            logger.info(f"    Nowy status: {new_status_platnosci}")
            return True
        else:
            logger.error(f"❌ Błąd zapisu po edycji kontrahenta: {kontrahent_key}")
            return False
        
    except Exception as e:
        logger.error(f"❌ Błąd edit_kontrahent_data: {e}")
        return False

# ==================== POZOSTAŁE FUNKCJE ====================

def parse_date(date_str):
    """Parsuje datę z różnych formatów"""
    if not date_str:
        return datetime.now().strftime('%Y-%m-%d')
    
    date_formats = ['%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y', '%d-%m-%Y', '%m/%d/%Y']
    
    for fmt in date_formats:
        try:
            parsed_date = datetime.strptime(date_str, fmt)
            return parsed_date.strftime('%Y-%m-%d')
        except ValueError:
            continue
    
    logger.warning(f"⚠️ Nie udało się sparsować daty: {date_str}")
    return datetime.now().strftime('%Y-%m-%d')

def parse_amount(amount_str):
    """Parsuje kwotę z tekstu"""
    if not amount_str:
        return 0
    
    try:
        clean_amount = re.sub(r'[^\d.,]', '', str(amount_str))
        clean_amount = clean_amount.replace(',', '.')
        
        if clean_amount.count('.') > 1:
            parts = clean_amount.split('.')
            clean_amount = ''.join(parts[:-1]) + '.' + parts[-1]
        
        return float(clean_amount)
    except ValueError:
        logger.warning(f"⚠️ Nie udało się sparsować kwoty: {amount_str}")
        return 0

def detect_document_type(text):
    """Wykrywa typ dokumentu"""
    text_upper = text.upper()
    
    if re.search(r'PRO\s*FORMA|PROFORMA', text_upper):
        return 'Proforma'
    elif re.search(r'KOREKTA', text_upper):
        return 'Korekta'
    elif re.search(r'RACHUNEK', text_upper):
        return 'Rachunek'
    
    return 'Faktura'

def detect_payroll_document_type(text):
    """Wykrywa typ dokumentu kadrowego"""
    text_lower = text.lower()
    
    payroll_keywords = [
        'pełnienie funkcji członka zarządu',
        'lista płac',
        'rachunek do umowy o dzieło',
        'rachunek do umowy zlecenia',
        'wynagrodzenie za',
        'do wypłaty:',
        'wynagrodzenie brutto'
    ]
    
    for keyword in payroll_keywords:
        if keyword in text_lower:
            if 'lista płac' in text_lower:
                return 'management_payroll'
            elif 'umowy o dzieło' in text_lower:
                return 'copyright_contract'
            elif 'umowy zlecenia' in text_lower:
                return 'commission_contract'
            else:
                return 'generic_payroll'
    
    return None

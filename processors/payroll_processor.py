# processors/payroll_processor.py
import logging
import re
import json
import os
from datetime import datetime
from config.settings import PAYROLL_BANK_ACCOUNTS_FILE

logger = logging.getLogger(__name__)

def load_bank_accounts():
    """Ładuje bazę numerów kont z pliku JSON"""
    try:
        if os.path.exists(PAYROLL_BANK_ACCOUNTS_FILE):
            with open(PAYROLL_BANK_ACCOUNTS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    except Exception as e:
        logger.error(f"Błąd ładowania kont: {e}")
        return {}

def save_bank_accounts(accounts):
    """Zapisuje bazę numerów kont do pliku JSON"""
    try:
        with open(PAYROLL_BANK_ACCOUNTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(accounts, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        logger.error(f"Błąd zapisu kont: {e}")
        return False

def get_bank_account_for_person(full_name):
    """Pobiera numer konta dla danej osoby"""
    accounts = load_bank_accounts()
    return accounts.get(full_name, '')

def save_bank_account_for_person(full_name, account_number):
    """Zapisuje numer konta dla danej osoby"""
    accounts = load_bank_accounts()
    accounts[full_name] = account_number
    return save_bank_accounts(accounts)

def extract_month_from_date(date_str):
    """Wyciąga miesiąc poprzedni z daty wystawienia"""
    try:
        for fmt in ['%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y', '%d-%m-%Y']:
            try:
                date_obj = datetime.strptime(date_str, fmt)
                if date_obj.month == 1:
                    prev_month = 12
                    prev_year = date_obj.year - 1
                else:
                    prev_month = date_obj.month - 1
                    prev_year = date_obj.year
                
                polish_months = ['', 'styczeń', 'luty', 'marzec', 'kwiecień', 'maj', 'czerwiec',
                'lipiec', 'sierpień', 'wrzesień', 'październik', 'listopad', 'grudzień']
                month_name = polish_months[prev_month]
                return f"{month_name} {prev_year}"
            except ValueError:
                continue
        
        return "miesiąc nieznany"
    except Exception as e:
        logger.error(f"Błąd wyciągania miesiąca: {e}")
        return "miesiąc nieznany"

def detect_payroll_document_type(text):
    """Automatycznie rozpoznaje typ dokumentu kadrowego"""
    text_lower = text.lower()
    
    payroll_keywords = [
        'pełnienie funkcji członka zarządu',
        'lista płac',
        'rachunek do umowy o dzieło', 
        'rachunek do umowy zlecenia',
        'wynagrodzenie za',
        'umowa o pracę',
        'umowa zlecenie',
        'umowa o dzieło',
        'do wypłaty:',
        'wynagrodzenie brutto',
        'składki społeczne',
        'składka zdrowotna'
    ]
    
    payroll_score = 0
    found_keywords = []
    for keyword in payroll_keywords:
        if keyword in text_lower:
            payroll_score += 1
            found_keywords.append(keyword)
            logger.info(f"🔍 Znaleziono keyword: '{keyword}'")
    
    logger.info(f"🎯 Payroll score: {payroll_score}/12 - keywords: {found_keywords}")
    
    # SERENA TEMP FIX: Wyłącz payroll processing dla testów
    if False and payroll_score >= 2:
        if 'pełnienie funkcji członka zarządu' in text_lower or 'lista płac' in text_lower:
            logger.info("✅ Rozpoznano: management_payroll")
            return 'management_payroll'
        elif 'rachunek do umowy o dzieło' in text_lower or 'umowa o dzieło' in text_lower:
            logger.info("✅ Rozpoznano: copyright_contract")
            return 'copyright_contract'
        elif 'rachunek do umowy zlecenia' in text_lower or 'umowa zlecenie' in text_lower:
            logger.info("✅ Rozpoznano: commission_contract")
            return 'commission_contract'
        else:
            logger.info("✅ Rozpoznano: generic_payroll")
            return 'generic_payroll'
    
    logger.info("❌ Nie rozpoznano jako rachunek kadrowy")
    return None


def process_payroll_document(text):
    """Główna funkcja przetwarzająca dokumenty kadrowe"""
    logger.info("💰 === ROZPOCZYNAM ANALIZĘ RACHUNKU KADROWEGO ===")
    
    doc_type = detect_payroll_document_type(text)
    logger.info(f"🎯 Wykryty typ: {doc_type}")
    
    # SERENA FIX: Jeśli nie rozpoznano typu, zwróć pustą listę
    if not doc_type:
        logger.info("❌ Nie rozpoznano typu - zwracam pustą listę")
        return []
    
    if doc_type == 'management_payroll':
        entries = parse_management_payroll(text)
    elif doc_type == 'copyright_contract':
        entries = parse_copyright_contract(text)
    elif doc_type == 'commission_contract':
        entries = parse_commission_contract(text)
    elif doc_type == 'generic_payroll':
        entries = parse_generic_payroll(text)
    else:
        logger.info("❌ Nie rozpoznano typu rachunku kadrowego")
        return []
    
    logger.info(f"✅ Znaleziono {len(entries)} wpisów kadrowych")
    return entries

def parse_commission_contract(text):
    """Parsuje rachunek do umowy zlecenia"""
    logger.info("📋 Parsowanie rachunku do umowy zlecenia")
    
    entries = []
    
    # POPRAWIONY REGEX - szukaj imienia w sekcji z danymi pracownika
    # Szukamy po "Rachunek nr" lub przed adresem
    name_patterns = [
        r'Rachunek nr \d+\s*\n\s*([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)\s+([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)',
        r'([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)\s+([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)\s*\n\s*ul\.',
        r'\n\s*([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)\s+([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)\s*\n\s*ul\.',
        # Fallback - ale pomijamy jeśli zawiera "Spółka", "sp.", "z o.o."
        r'([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)\s+([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)'
    ]
    
    full_name = "Nieznane imię nazwisko"
    for pattern in name_patterns:
        name_match = re.search(pattern, text)
        if name_match:
            potential_name = f"{name_match.group(1)} {name_match.group(2)}"
            # Odrzuć jeśli to nazwa firmy
            if not any(word in potential_name.lower() for word in ['spółka', 'sp.', 'z.o.o', 'artyz']):
                full_name = potential_name
                logger.info(f"🔍 Znaleziono imię: {full_name}")
                break
    
    # POPRAWIONY REGEX - obsługa polskiego formatu kwot
    amount_patterns = [
        r'Do wypłaty[:\s]*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]{2})?)',  # 4.200,00
        r'do wypłaty[:\s]*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]{2})?)',
        r'Do wypłaty[:\s]*([0-9]+(?:,[0-9]{2})?)',  # 4200,00
        r'Kwota brutto[:\s]*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]{2})?)',
        r'kwota brutto[:\s]*([0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]{2})?)',
        r'([0-9]{1,3}(?:\.[0-9]{3})*,[0-9]{2})\s*(?:PLN|zł|złotych)'  # szukaj przed PLN/zł
    ]
    
    net_amount = 0
    for pattern in amount_patterns:
        amount_match = re.search(pattern, text, re.IGNORECASE)
        if amount_match:
            amount_str = amount_match.group(1)
            logger.info(f"🔍 Znaleziono kwotę raw: '{amount_str}'")
            
            try:
                # Konwertuj polski format na float
                # 4.200,00 -> 4200.00
                amount_str = amount_str.replace('.', '').replace(',', '.')
                net_amount = float(amount_str)
                logger.info(f"💰 Skonwertowano kwotę: {net_amount} PLN")
                break
            except ValueError as e:
                logger.error(f"❌ Błąd konwersji kwoty: {e}")
                continue
    
    # Wyciągnij datę
    date_patterns = [
        r'(\d{4}-\d{2}-\d{2})',
        r'(\d{2}\.\d{2}\.\d{4})',
        r'(\d{2}/\d{2}/\d{4})'
    ]
    
    issue_date = datetime.now().strftime('%Y-%m-%d')
    for pattern in date_patterns:
        date_match = re.search(pattern, text)
        if date_match:
            date_str = date_match.group(1)
            try:
                if '-' in date_str:
                    issue_date = date_str
                elif '.' in date_str:
                    date_obj = datetime.strptime(date_str, '%d.%m.%Y')
                    issue_date = date_obj.strftime('%Y-%m-%d')
                elif '/' in date_str:
                    date_obj = datetime.strptime(date_str, '%d/%m/%Y')
                    issue_date = date_obj.strftime('%Y-%m-%d')
                break
            except ValueError:
                continue
    
    # Wyciągnij numer rachunku
    doc_number_patterns = [
        r'Rachunek nr\s*(\d+)',
        r'rachunek nr\s*(\d+)',
        r'Nr\s*(\d+)',
        r'nr\s*(\d+)'
    ]
    
    document_number = "Brak numeru"
    for pattern in doc_number_patterns:
        doc_match = re.search(pattern, text, re.IGNORECASE)
        if doc_match:
            document_number = f"Rachunek nr {doc_match.group(1)}"
            break
    
    # Określ miesiąc pracy (poprzedni miesiąc od daty rachunku)
    payroll_month = extract_month_from_date(issue_date)
    
    entry = {
        'full_name': full_name,
        'net_amount': net_amount,
        'issue_date': issue_date,
        'document_number': document_number,
        'payroll_month': payroll_month
    }
    
    entries.append(entry)
    logger.info(f"✅ Sparsowano: {full_name}, {net_amount} PLN, {payroll_month}")
    
    return entries

def parse_management_payroll(text):
    """Parsuje listę płac zarządu"""
    logger.info("👔 Parsowanie listy płac zarządu")
    
    entries = []
    
    # Szukaj pozycji w liście płac
    lines = text.split('\n')
    for line in lines:
        # Szukaj linii z imieniem, nazwiskiem i kwotą
        name_amount_match = re.search(r'([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)\s+([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+).*?([0-9.,]+)', line)
        if name_amount_match:
            full_name = f"{name_amount_match.group(1)} {name_amount_match.group(2)}"
            try:
                net_amount = float(name_amount_match.group(3).replace(',', '.').replace(' ', ''))
                
                # Wyciągnij datę z dokumentu
                date_match = re.search(r'(\d{4}-\d{2}-\d{2})', text)
                issue_date = date_match.group(1) if date_match else datetime.now().strftime('%Y-%m-%d')
                
                entry = {
                    'full_name': full_name,
                    'net_amount': net_amount,
                    'issue_date': issue_date,
                    'document_number': 'Lista płac',
                    'payroll_month': extract_month_from_date(issue_date)
                }
                
                entries.append(entry)
                logger.info(f"✅ Zarząd: {full_name}, {net_amount} PLN")
            except ValueError:
                continue
    
    return entries

def parse_copyright_contract(text):
    """Parsuje rachunek do umowy o dzieło"""
    logger.info("📝 Parsowanie rachunku do umowy o dzieło")
    
    # Podobna logika do commission_contract, ale inne keywords
    entries = []
    
    name_match = re.search(r'([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)\s+([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)', text)
    full_name = f"{name_match.group(1)} {name_match.group(2)}" if name_match else "Nieznane imię nazwisko"
    
    # Kwoty dla umowy o dzieło
    amount_patterns = [
        r'Do wypłaty[:\s]*([0-9.,]+)',
        r'Wynagrodzenie[:\s]*([0-9.,]+)',
        r'Kwota[:\s]*([0-9.,]+)'
    ]
    
    net_amount = 0
    for pattern in amount_patterns:
        amount_match = re.search(pattern, text, re.IGNORECASE)
        if amount_match:
            try:
                net_amount = float(amount_match.group(1).replace(',', '.').replace(' ', ''))
                break
            except ValueError:
                continue
    
    date_match = re.search(r'(\d{4}-\d{2}-\d{2})', text)
    issue_date = date_match.group(1) if date_match else datetime.now().strftime('%Y-%m-%d')
    
    entry = {
        'full_name': full_name,
        'net_amount': net_amount,
        'issue_date': issue_date,
        'document_number': 'Umowa o dzieło',
        'payroll_month': extract_month_from_date(issue_date)
    }
    
    entries.append(entry)
    logger.info(f"✅ Umowa o dzieło: {full_name}, {net_amount} PLN")
    
    return entries

def parse_generic_payroll(text):
    """Parsuje ogólny rachunek kadrowy"""
    logger.info("📄 Parsowanie ogólnego rachunku kadrowego")
    
    entries = []
    
    name_match = re.search(r'([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)\s+([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)', text)
    full_name = f"{name_match.group(1)} {name_match.group(2)}" if name_match else "Nieznane imię nazwisko"
    
    # Ogólne wzorce dla kwot
    amount_patterns = [
        r'([0-9.,]+)\s*PLN',
        r'([0-9.,]+)\s*zł',
        r'Kwota[:\s]*([0-9.,]+)',
        r'([0-9.,]+)'
    ]
    
    net_amount = 0
    for pattern in amount_patterns:
        amount_matches = re.findall(pattern, text)
        if amount_matches:
            for match in amount_matches:
                try:
                    amount = float(match.replace(',', '.').replace(' ', ''))
                    if amount > 100:  # Prawdopodobnie wynagrodzenie
                        net_amount = amount
                        break
                except ValueError:
                    continue
            if net_amount > 0:
                break
    
    date_match = re.search(r'(\d{4}-\d{2}-\d{2})', text)
    issue_date = date_match.group(1) if date_match else datetime.now().strftime('%Y-%m-%d')
    
    entry = {
        'full_name': full_name,
        'net_amount': net_amount,
        'issue_date': issue_date,
        'document_number': 'Rachunek kadrowy',
        'payroll_month': extract_month_from_date(issue_date)
    }
    
    entries.append(entry)
    logger.info(f"✅ Ogólny rachunek: {full_name}, {net_amount} PLN")
    
    return entries

def prepare_payroll_data_for_sheets(payroll_entry):
    """Przygotowuje dane wynagrodzenia do zapisu w Google Sheets v1.05"""
    from services.google_sheets import get_next_lp_v105
    
    bank_account = get_bank_account_for_person(payroll_entry['full_name'])
    
    # 🆕 Oblicz termin płatności (+7 dni od daty wystawienia)
    try:
        from datetime import timedelta
        issue_date = datetime.strptime(payroll_entry['issue_date'], '%Y-%m-%d')
        due_date = issue_date + timedelta(days=7)
        termin_platnosci = due_date.strftime('%Y-%m-%d')
    except:
        # Fallback - +7 dni od dzisiaj
        from datetime import timedelta
        due_date = datetime.now() + timedelta(days=7)
        termin_platnosci = due_date.strftime('%Y-%m-%d')
    
    return {
        'lp': get_next_lp_v105(),
        'typ': 'Rachunek',
        'data_dodania': datetime.now().strftime('%Y-%m-%d'),
        'data_wystawienia': payroll_entry['issue_date'],
        'numer_faktury': payroll_entry['document_number'],
        'kontrahent': payroll_entry['full_name'],
        'przedmiot': f"Wynagrodzenie za {payroll_entry['payroll_month']}",
        'kwota_netto': payroll_entry['net_amount'],
        'vat': 0,
        'brutto': payroll_entry['net_amount'],
        'weryfikacja': True,
        'status_platnosci': 'Nieopłacona',
        'termin_platnosci': termin_platnosci,  # 🆕 +7 dni od daty wystawienia
        'typ_kosztu': 'Stały',
        'kategoria': 'Wynagrodzenia',
        'lokal': 'CENTRALA',
        'numer_konta': bank_account,
        'nip': '',
        'drive_link': '',
        'currency': 'PLN',
        'exchange_rate': 1.0
    }

# processors/invoice_processor.py - Invoice processing operations
import logging
import os
import re
from datetime import datetime

from services.currency_service import detect_currency_from_text, get_exchange_rate, convert_to_pln, format_currency_info
from services.openai_service import analyze_invoice_with_ai, generate_smart_description_with_ai
from services.google_ai import extract_with_google_doc_ai, GOOGLE_DOC_AI_AVAILABLE
from services.google_sheets import get_next_lp_v105, check_duplicates, detect_proforma_match, detect_existing_invoice_for_proforma, add_proforma_as_paid
from processors.pdf_processor import extract_text_from_pdf, extract_text_from_document, is_pdf_scanned
from utils.file_utils import archive_file
from utils.text_utils import get_kontrahent_suggestions  # 🆕 NOWY: Sugestie kontrahentów
from processors.payroll_processor import process_payroll_document, prepare_payroll_data_for_sheets
from services.universal_parser import parse_document_universal  # v1.4: ML parser
from services.email_service import send_to_saldeo  # SendGrid Saldeo integration

logger = logging.getLogger(__name__)

def detect_paragon(text):
    """🔧 FIX: Lepsze wykrywanie paragonów (faktur uproszczonych)"""
    text_upper = text.upper()
    
    # 🔧 KLUCZOWA ZMIANA: Jeśli ma termin płatności → NIE jest paragon
    # Paragony NIGDY nie mają terminu płatności
    # 🆕 NAPRAWIONY PATTERN - obsługuje "zaplaty" bez polskich znaków
    if re.search(r'termin płatności|termin zapłaty|termin zaplaty|payment due|termin platnosci|due date', text, re.IGNORECASE):
        logger.info(f"🔧 NIE paragon - znaleziono termin płatności")
        return False
    
    # 🔧 FIX: Pozytywne słowa kluczowe dla paragonów
    paragon_keywords = [
        'PARAGON FISKALNY', 'PARAGON', 'FAKTURA UPROSZCZONA',
        'FISKALNY', 'SPRZEDAŻ DETALICZNA', 'RACHUNEK UPROSZCZONY'
    ]
    
    # 🆕 FIX: Negatywne słowa - jeśli są to NIE paragon
    not_paragon_keywords = [
        'FAKTURA VAT', 'FAKTURA NR', 'INVOICE', 'PRO FORMA', 'PROFORMA',
        'RACHUNEK NR',  # 🆕 Dodane - rachunki z numerem to faktury
        'PRZEDSIĘBIORSTWO OBSL', 'PKS',  # 🆕 NOWY: PKS faktura to zawsze faktura!
        'SPRZEDAWCA:'  # 🆕 NOWY: Jeśli ma sekcję sprzedawcy → faktura
    ]
    
    # Sprawdź negatywne słowa NAJPIERW
    for keyword in not_paragon_keywords:
        if keyword in text_upper:
            logger.info(f"🔧 NIE paragon - znaleziono: {keyword}")
            return False
    
    # Potem sprawdź pozytywne słowa kluczowe
    for keyword in paragon_keywords:
        if keyword in text_upper:
            logger.info(f"🆕 Wykryto paragon - słowo kluczowe: {keyword}")
            return True
    
    # Sprawdź NIP nabywcy (nasz firmowy NIP) - tylko jeśli brak innych wskazówek
    our_nip_patterns = [
        r'955\s*240\s*60\s*35',
        r'955-240-60-35',
        r'95524060\s*35',
        r'9552406035',
        r'955-24-06-035',
        r'NIP\s*nabywcy[:\s]*955\s*240\s*60\s*35'
    ]
    
    for pattern in our_nip_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            logger.info(f"🆕 Możliwy paragon - znaleziono nasz NIP nabywcy: {pattern}")
            return True
    
    return False

def validate_and_fix_amounts(brutto, vat, netto, is_paragon=False):
    """🔧 FIX: Waliduje i naprawia kwoty + wykrywa błędne mapowanie"""
    messages = []
    
    # Konwertuj na float
    try:
        brutto_val = float(brutto) if brutto else 0
        vat_val = float(vat) if vat else 0
        netto_val = float(netto) if netto else 0
    except (ValueError, TypeError):
        return brutto, vat, netto, ["Błąd konwersji kwot"]
    
    # 🔧 FIX: Wykryj błędne mapowanie (brutto trafia do netto/VAT)
    # Jeśli netto lub VAT są większe niż brutto - to błąd mapowania
    if netto_val > brutto_val and brutto_val > 0:
        logger.warning(f"🔧 WYKRYTO BŁĄD: netto ({netto_val}) > brutto ({brutto_val})")
        messages.append(f"Wykryto błąd mapowania kwot - naprawiono")
        # Prawdopodobnie brutto trafiło do netto
        return brutto_val, vat_val, round(brutto_val - vat_val, 2), messages
    
    if vat_val > brutto_val and brutto_val > 0:
        logger.warning(f"🔧 WYKRYTO BŁĄD: VAT ({vat_val}) > brutto ({brutto_val})")
        messages.append(f"Wykryto błąd mapowania VAT - naprawiono")
        # Prawdopodobnie brutto trafiło do VAT
        return brutto_val, round(brutto_val * 0.23, 2), round(brutto_val * 0.77, 2), messages
    
    # 🔧 FIX: Jeśli netto + VAT != brutto, oblicz brakującą wartość
    if brutto_val > 0 and netto_val > 0 and vat_val > 0:
        expected_brutto = netto_val + vat_val
        if abs(brutto_val - expected_brutto) > 0.01:
            messages.append(f"Przeliczono brutto: {expected_brutto:.2f} zł (było: {brutto_val:.2f} zł)")
            return expected_brutto, vat_val, netto_val, messages
    
    # Sprawdź czy kwoty się zgadzają (tolerancja 0.01)
    if brutto_val > 0 and vat_val > 0:
        expected_netto = round(brutto_val - vat_val, 2)
        if abs(netto_val - expected_netto) > 0.01:
            messages.append(f"Przeliczono kwotę netto: {expected_netto:.2f} zł (było: {netto_val:.2f} zł)")
            logger.info(f"🔧 Naprawiono kwotę netto: {netto_val} → {expected_netto}")
            return brutto_val, vat_val, expected_netto, messages
    
    return brutto_val, vat_val, netto_val, messages

def process_single_document(file_path, filename, original_file=None, override_lp=None):
    """🔧 v1.05 - Przetwarza pojedynczy dokument + WALUTY + poprawki cleanup"""
    try:
        logger.info(f"📄 === ROZPOCZYNAM PRZETWARZANIE: {filename} ===")
        logger.info(f"📌 Przetwarzam: {filename}")
        
        # Sprawdź czy plik istnieje
        import os
        if not os.path.exists(file_path):
            return {
                'success': False,
                'filename': filename,
                'error': f'Plik nie istnieje: {file_path}',
                'type': 'error'
            }
        
        with open(file_path, 'rb') as file:
            text, google_structured_data = extract_text_from_document(file, filename)
            
            # Sprawdź czy extract_text_from_document zwrócił błąd (string) zamiast tekstu
            if isinstance(text, str) and ("Google Document AI wymaga" in text or "Brak dostępu" in text or "Przekroczono limit" in text):
                return {
                    'success': False,
                    'filename': filename,
                    'error': text,
                    'type': 'error'
                }
            
            if not text or len(text.strip()) < 10:  # Obniżony próg dla obrazów
                return {
                    'success': False,
                    'filename': filename,
                    'error': 'Za mało tekstu w dokumencie',
                    'type': 'error'
                }
            # 🔧 FIX: Wykryj typ dokumentu - FAKTURA ma priorytet nad RACHUNEK
            def detect_document_type(text):
                if detect_paragon(text):
                    return 'Faktura uproszczona'
                elif re.search(r'PRO\s*FORMA|PROFORMA', text, re.IGNORECASE):
                    return 'Proforma'
                elif re.search(r'KOREKTA', text, re.IGNORECASE):
                    return 'Korekta'
                # 🆕 NOWY: Faktura zaliczkowa - sprawdź przed zwykłą fakturą
                elif re.search(r'FAKTURA\s+(ZALICZKOWA|zaliczkowa)|ZALICZKOWA\s+FAKTURA|zaliczkowa\s+faktura', text, re.IGNORECASE):
                    return 'Faktura zaliczkowa'
                # 🆕 NOWY: FAKTURA ma priorytet - sprawdź NAJPIERW
                elif re.search(r'FAKTURA\s+nr|FAKTURA\s+NR|Faktura\s+nr', text):
                    return 'Faktura'
                elif re.search(r'FAKTURA', text, re.IGNORECASE):
                    return 'Faktura'
                # 🔧 RACHUNEK tylko jeśli nie ma słowa "FAKTURA"
                elif re.search(r'RACHUNEK', text, re.IGNORECASE) and not re.search(r'FAKTURA', text, re.IGNORECASE):
                    return 'Rachunek'
                return 'Faktura'
            
            document_type = detect_document_type(text)
            logger.info(f"📄 Wykryty typ dokumentu: {document_type}")

            # 🔧 KLUCZ: Sprawdź czy to rachunek kadrowy PRZED sprawdzaniem faktury
            logger.info("🔍 Sprawdzam czy to rachunek kadrowy...")
            payroll_entries = process_payroll_document(text)
            logger.info(f"💰 Payroll entries znalezione: {len(payroll_entries) if payroll_entries else 0}")
            
            if payroll_entries:
                logger.info(f"💰 {filename} - rachunek kadrowy ({len(payroll_entries)} osób)")
                
                prepared_entries = []
                missing_accounts = []
                all_duplicates = []  # 🆕 NOWY: Zbierz wszystkie duplikaty
                
                for entry in payroll_entries:
                    prepared_data = prepare_payroll_data_for_sheets(entry)
                    
                    # 🆕 NOWY: Sprawdź duplikaty dla każdej osoby
                    from services.google_sheets import check_payroll_duplicates
                    logger.info(f"🔍 Sprawdzam duplikaty dla: {prepared_data['kontrahent']}, {prepared_data['brutto']} PLN, {prepared_data['data_wystawienia']}")
                    
                    person_duplicates = check_payroll_duplicates(
                        prepared_data['kontrahent'],
                        prepared_data['brutto'],
                        prepared_data['data_wystawienia']
                    )
                    
                    if person_duplicates:
                        logger.warning(f"⚠️ Duplikaty dla {prepared_data['kontrahent']}: {len(person_duplicates)}")
                        # Dodaj info o duplikatach do entry
                        prepared_data['duplicates'] = person_duplicates
                        prepared_data['has_duplicates'] = True
                        all_duplicates.extend(person_duplicates)
                    else:
                        prepared_data['duplicates'] = []
                        prepared_data['has_duplicates'] = False
                    
                    prepared_entries.append(prepared_data)
                    
                    if not prepared_data['numer_konta']:
                        missing_accounts.append(entry['full_name'])
                
                # 🆕 Archiwizuj plik lokalnie
                archive_source = original_file if original_file else file_path
                archive_file(archive_source, 'payroll', {
                    'entries': payroll_entries,
                    'count': len(payroll_entries)
                })
                
                # 🆕 Synology WebDAV wyłączony - za wolny przez QuickConnect
                # TODO: Rozważyć lokalny rsync/cron do NAS gdy będzie VPN/LAN
                logger.info(f"✅ Plik zarchiwizowany lokalnie (payroll)")
                
                return {
                    'success': True,
                    'filename': filename,
                    'type': 'payroll',
                    'entries': prepared_entries,
                    'missing_accounts': missing_accounts,
                    'count': len(prepared_entries),
                    'duplicates': all_duplicates,  # 🆕 NOWY: Wszystkie duplikaty
                    'has_duplicates': len(all_duplicates) > 0  # 🆕 NOWY: Czy są duplikaty
                }
            
            else:
                # To zwykła faktura - v1.05 LOGIC + WALUTY 🆕💱
                logger.info(f"📄 {filename} - faktura")
                
                # 🆕 Wykryj czy to paragon
                is_paragon = (document_type == 'Faktura uproszczona')
                logger.info(f"🆕 Czy paragon: {is_paragon}")
                
                if google_structured_data and len(google_structured_data) >= 3:
                    logger.info(f"🔍 DEBUG - Google AI znalazł {len(google_structured_data)} pól")
                    logger.info(f"🔍 DEBUG - Google AI data: {google_structured_data}")
                    invoice_data = google_structured_data
                    
                    defaults = {
                        'data_wystawienia': datetime.now().strftime('%Y-%m-%d'),
                        'numer_faktury': 'Do uzupełnienia',
                        'kontrahent': 'Do uzupełnienia',
                        'nip': 'Do uzupełnienia', 
                        'kwota_netto': 0,
                        'vat': 0,
                        'brutto': 0,
                        'numer_konta': 'Do uzupełnienia' if not is_paragon else '',
                        'termin_platnosci': ''  # 🆕 Domyślnie pusty
                    }
                    
                    for key, default_value in defaults.items():
                        if key not in invoice_data:
                            invoice_data[key] = default_value
                    
                    # 🆕 Waliduj i napraw kwoty
                    corrected_brutto, corrected_vat, corrected_netto, amount_messages = validate_and_fix_amounts(
                        invoice_data.get('brutto', 0),
                        invoice_data.get('vat', 0), 
                        invoice_data.get('kwota_netto', 0),
                        is_paragon
                    )
                    
                    invoice_data['brutto'] = corrected_brutto
                    invoice_data['vat'] = corrected_vat
                    invoice_data['kwota_netto'] = corrected_netto
                    
                    # Dodaj komunikaty o przeliczeniach
                    if amount_messages:
                        logger.info(f"🔧 Komunikaty przeliczenia: {amount_messages}")
                        invoice_data['amount_corrections'] = amount_messages
                    
                    line_items_text = invoice_data.get('szczegoly_pozycji', '')
                    invoice_data['przedmiot'] = generate_smart_description_with_ai(text, line_items_text)
                
                else:
                    logger.info(f"🔍 DEBUG - Google AI nie znalazł wystarczająco, próbuję OpenAI...")
                    invoice_data = analyze_invoice_with_ai(text)
                    logger.info(f"🔍 DEBUG - OpenAI result: {invoice_data}")
                    
                    if not invoice_data:
                        invoice_data = {
                            'data_wystawienia': datetime.now().strftime('%Y-%m-%d'),
                            'numer_faktury': 'Nie rozpoznano',
                            'kontrahent': 'Nie rozpoznano',
                            'nip': 'Nie rozpoznano',
                            'kwota_netto': 0,
                            'vat': 0,
                            'brutto': 0,
                            'numer_konta': 'Nie rozpoznano' if not is_paragon else '',
                            'termin_platnosci': ''  # 🆕 Domyślnie pusty
                        }
                    
                    # 🆕 Waliduj i napraw kwoty także dla OpenAI
                    corrected_brutto, corrected_vat, corrected_netto, amount_messages = validate_and_fix_amounts(
                        invoice_data.get('brutto', 0),
                        invoice_data.get('vat', 0), 
                        invoice_data.get('kwota_netto', 0),
                        is_paragon
                    )
                    
                    invoice_data['brutto'] = corrected_brutto
                    invoice_data['vat'] = corrected_vat
                    invoice_data['kwota_netto'] = corrected_netto
                    
                    if amount_messages:
                        logger.info(f"🔧 Komunikaty przeliczenia (OpenAI): {amount_messages}")
                        invoice_data['amount_corrections'] = amount_messages
                    
                    invoice_data['przedmiot'] = generate_smart_description_with_ai(text)
                
                # 🆕 v1.05 WALUTY - WYKRYJ I KONWERTUJ 💱
                currency = detect_currency_from_text(text)
                invoice_data['currency'] = currency
                invoice_data['exchange_rate'] = 1.0
                
                if currency != 'PLN':
                    logger.info(f"💱 Faktura w walucie obcej: {currency}")
                    
                    exchange_rate = get_exchange_rate(currency, invoice_data.get('data_wystawienia'))
                    
                    if exchange_rate:
                        invoice_data['exchange_rate'] = exchange_rate
                        
                        # Zachowaj oryginalne kwoty
                        for field in ['kwota_netto', 'vat', 'brutto']:
                            if invoice_data.get(field):
                                original_amount = invoice_data[field]
                                pln_amount = convert_to_pln(original_amount, currency, exchange_rate)
                                
                                # Zachowaj oryginalne kwoty w nowych polach
                                invoice_data[f'{field}_original'] = original_amount
                                invoice_data[f'{field}_currency'] = currency
                                
                                # Ustaw kwoty PLN (do Google Sheets)
                                invoice_data[field] = pln_amount
                        
                        # Dodaj informację o walucie do przedmiotu
                        original_brutto = invoice_data.get('brutto_original', 0)
                        currency_info = format_currency_info(original_brutto, currency, exchange_rate)
                        invoice_data['przedmiot'] += currency_info
                        
                        logger.info(f"💱 Skonwertowano fakturę z {currency} na PLN (kurs: {exchange_rate})")
                    else:
                        logger.warning(f"⚠️ Nie udało się pobrać kursu {currency} - kwoty pozostają bez zmian")
                
                # v1.4: Wzbogać dane o universal parser z confidence
                try:
                    logger.info("🎓 Wywołuję Universal Parser v1.4...")
                    universal_result = parse_document_universal(
                        text, 
                        google_ai_data=invoice_data  # Przekaż już rozpoznane dane
                    )
                    
                    # Jeśli universal parser znalazł lepsze dane, użyj ich
                    if universal_result:
                        # Zachowaj oryginalne dane dla uczenia
                        original_data = invoice_data.copy()
                        
                        # Zaktualizuj dane z universal parser
                        for field in ['kontrahent', 'nip', 'kwota_netto', 'vat', 'brutto', 
                                     'termin_platnosci', 'numer']:
                            if field in universal_result and universal_result[field]:
                                # Jeśli universal parser ma inną wartość, użyj jej
                                if str(invoice_data.get(field, '')) != str(universal_result[field]):
                                    logger.info(f"🎓 Universal Parser poprawia {field}: '{invoice_data.get(field)}' → '{universal_result[field]}'")
                                    invoice_data[field] = universal_result[field]
                        
                        # Dodaj confidence levels
                        if 'confidence' in universal_result:
                            invoice_data['confidence'] = universal_result['confidence']
                            logger.info(f"🎓 Confidence levels: {universal_result['confidence']}")
                        else:
                            # Domyślne confidence jeśli universal parser nie zwrócił
                            invoice_data['confidence'] = {
                                'overall': 0.7,
                                'kontrahent': 0.7,
                                'numer': 0.7,
                                'kwota_netto': 0.8,
                                'vat': 0.8,
                                'brutto': 0.8,
                                'termin_platnosci': 0.6
                            }
                        
                        # Dodaj sugestie z pamięci jeśli są
                        if 'sugestie' in universal_result:
                            invoice_data['sugestie'] = universal_result['sugestie']
                            
                except Exception as e:
                    logger.warning(f"⚠️ Universal Parser error: {e}")
                    # Nie blokuj procesu - kontynuuj ze starym systemem
                    # Dodaj domyślne confidence
                    invoice_data['confidence'] = {
                        'overall': 0.6,
                        'kontrahent': 0.6,
                        'numer': 0.6,
                        'kwota_netto': 0.7,
                        'vat': 0.7,
                        'brutto': 0.7,
                        'termin_platnosci': 0.5
                    }
                
                # 🆕 NOWY INTELIGENTNY SYSTEM KONTRAHENTÓW - Stary system
                kontrahent_nip = invoice_data.get('nip', '')
                kontrahent_name = invoice_data.get('kontrahent', '')

                logger.info(f"🔍 DEBUG SUGESTIE - PRZED: NIP='{kontrahent_nip}', Kontrahent='{kontrahent_name}'")
                
                # Sprawdź czy mamy sugestie dla tego kontrahenta
                kontrahent_suggestions = get_kontrahent_suggestions(
                    kontrahent_nip,
                    kontrahent_name
                )
                

                logger.info(f"🔍 DEBUG SUGESTIE - PO: wynik={kontrahent_suggestions}")

                

                if kontrahent_suggestions:

                    logger.info(f"🤖 SYSTEM UCZĄCY SIĘ: Znaleziono sugestie dla '{invoice_data.get('kontrahent', '')}'")
                    
                    # Auto-wypełnij pola na podstawie sugestii
                    if kontrahent_suggestions.get('lokal'):
                        invoice_data['lokal'] = kontrahent_suggestions['lokal']
                        logger.info(f"  📍 Auto-lokal: {kontrahent_suggestions['lokal']}")
                    
                    if kontrahent_suggestions.get('kategoria'):
                        invoice_data['kategoria'] = kontrahent_suggestions['kategoria']
                        logger.info(f"  📁 Auto-kategoria: {kontrahent_suggestions['kategoria']}")
                    
                    if kontrahent_suggestions.get('status_platnosci'):
                        invoice_data['status_platnosci'] = kontrahent_suggestions['status_platnosci']
                        logger.info(f"  💳 Auto-status: {kontrahent_suggestions['status_platnosci']}")
                        
                        # Jeśli status = Opłacona → usuń termin płatności
                        if kontrahent_suggestions['status_platnosci'] == 'Opłacona':
                            invoice_data['termin_platnosci'] = ''
                            logger.info(f"  💳 Auto-status=Opłacona → usunięto termin płatności")
                    
                    # Dodaj info o sugestiach do response
                    invoice_data['ai_suggestions'] = kontrahent_suggestions
                    invoice_data['ai_suggestions']['applied'] = True
                    
                else:

                    logger.info(f"📚 Brak sugestii dla kontrahenta: '{invoice_data.get('kontrahent', 'UNKNOWN')}'")
                    invoice_data['ai_suggestions'] = {'applied': False}
                
                # 🧠 PAMIĘĆ KONTRAHENTÓW: Sprawdź też nową pamięć z universal parser
                if 'sugestie' in invoice_data:
                    logger.info(f"🧠 Znaleziono sugestie z universal parser: {invoice_data['sugestie']}")
                    # Sugestie z universal parser mają priorytet
                    if invoice_data['sugestie'].get('suggested'):
                        invoice_data['ai_suggestions'] = invoice_data['sugestie']
                        invoice_data['ai_suggestions']['applied'] = True
                
                # v1.05 POZOSTAŁE POLA 🆕
                # 🆕 FIX: Użyj override_lp jeśli podano (dla batch processing)
                if override_lp:
                    invoice_data['lp'] = override_lp
                    logger.info(f"🔢 Używam override LP: {override_lp}")
                else:
                    invoice_data['lp'] = get_next_lp_v105()
                invoice_data['typ'] = document_type  # 🔧 FIX: Użyj wykrytego typu
                invoice_data['data_dodania'] = datetime.now().strftime('%Y-%m-%d')
                invoice_data['weryfikacja'] = False
                invoice_data['drive_link'] = ''
                invoice_data['synology_link'] = ''  # Puste - używamy lokalnego archiwum
                
                # 🔧 FIX: Business logic + poprawione domyślne wartości + opłacona = pusty termin
                if is_paragon:
                    # 🆕 Domyślne wartości dla paragonów (ale BEZ auto-opłacona!)
                    invoice_data['kategoria'] = 'Koszty centrala'
                    invoice_data['typ_kosztu'] = 'Zmienny' 
                    invoice_data['lokal'] = 'CENTRALA'
                    # 🔧 FIX: NIE ustawiaj automatycznie "Opłacona" - niech użytkownik wybierze
                    if 'status_platnosci' not in invoice_data:
                        invoice_data['status_platnosci'] = 'Nieopłacona'
                
                # 🔧 FIX: Sprawdź ponownie status po ustawieniu domyślnych wartości
                if invoice_data.get('status_platnosci') == 'Opłacona':
                    invoice_data['termin_platnosci'] = ''
                    logger.info(f"💰 Status=Opłacona (po ustawieniu domyślnych) → usunięto termin płatności")
                    logger.info(f"🆕 Ustawiono domyślne wartości dla paragonu (status: {invoice_data['status_platnosci']})")
                else:
                    # 🔧 FIX: Business logic - NIE NADPISUJ sugestii AI!
                    # Tylko ustaw domyślne wartości jeśli sugestie ich nie ustawiły
                    

                    
                    # Kategoria - tylko jeśli brak sugestii
                    if 'kategoria' not in invoice_data or invoice_data.get('kategoria') in ['Do ustalenia', None, '']:
                        suggested_kategoria = categorize_expense(
                            invoice_data.get('kontrahent', ''),
                            invoice_data.get('przedmiot', '')
                        )
                        invoice_data['kategoria'] = suggested_kategoria
                        logger.info(f"🔧 Ustawiono kategorię (brak sugestii): {suggested_kategoria}")
                    
                    # Typ kosztu - zawsze na podstawie kategorii
                    invoice_data['typ_kosztu'] = determine_cost_type(invoice_data['kategoria'])
                    
                    # Lokal - tylko jeśli brak sugestii  
                    if 'lokal' not in invoice_data or invoice_data.get('lokal') in ['Do ustalenia', None, '']:
                        invoice_data['lokal'] = 'Do ustalenia'
                        logger.info(f"🔧 Ustawiono lokal (brak sugestii): Do ustalenia")
                    
                    # Status płatności - tylko jeśli brak sugestii
                    if 'status_platnosci' not in invoice_data or invoice_data.get('status_platnosci') in [None, '']:
                        invoice_data['status_platnosci'] = 'Nieopłacona'
                        logger.info(f"🔧 Ustawiono status (brak sugestii): Nieopłacona")

                
                # 🔧 FIX: Jeśli status = "Opłacona" → automatycznie usuń termin płatności
                if invoice_data.get('status_platnosci') == 'Opłacona':
                    invoice_data['termin_platnosci'] = ''
                    logger.info(f"💰 Status=Opłacona → usunięto termin płatności")
                
                # 🆕 DODATKOWO: Jeśli termin jest pusty ale status nie opłacona - zostaw pusty
                # (użytkownik może ręcznie ustawić pusty termin dla opłaconych)
                
                # 🆕 v1.05 - SPRAWDŹ DUPLIKATY
                logger.info(f"🔍 Sprawdzam duplikaty dla: {invoice_data.get('kontrahent', '')}, {invoice_data.get('brutto', 0)} PLN brutto")
                
                # DEBUG usunięty - był zapis do /tmp/
                
                logger.info(f"🔍 BATCH: Sprawdzam duplikaty dla: numer={invoice_data.get('numer_faktury', '')}, NIP={invoice_data.get('nip', '')}, kontrahent={invoice_data.get('kontrahent', '')}")
                duplicates = check_duplicates(
                    invoice_data.get('kontrahent', ''),
                    invoice_data.get('netto', 0),  # Kwota netto
                    invoice_data.get('brutto', 0),  # Kwota brutto
                    invoice_data.get('data_wystawienia', ''),
                    invoice_data.get('numer_faktury', ''),
                    invoice_data.get('nip', ''),
                    invoice_data.get('typ', document_type)  # Użyj właściwego typu dokumentu
                )
                logger.info(f"🔍 BATCH: Wynik duplikatów: {len(duplicates)} znalezionych")
                
                if duplicates:
                    logger.info(f"⚠️ Znaleziono {len(duplicates)} duplikatów")
                
                # DEBUG usunięty - był zapis do /tmp/
                
                # 🆕 v1.05 - SPRAWDŹ PROFORMA MATCH + NIP (gdy dodajemy FAKTURĘ)
                proforma_match = None
                existing_invoice_match = None
                
                if document_type == "Proforma":
                    # 🆕 MECHANIZM ODWROTNY: Proforma szuka faktury
                    logger.info(f"🔍 PROFORMA DODAWANA: Szukam istniejącej faktury")
                    existing_invoice_match = detect_existing_invoice_for_proforma(
                        invoice_data.get('numer_faktury', ''),
                        invoice_data.get('kontrahent', ''),
                        invoice_data.get('brutto', 0),
                        text,
                        invoice_data.get('data_wystawienia')
                    )
                    
                    if existing_invoice_match:
                        logger.info(f"✅ PROFORMA: Znaleziono powiązaną fakturę: {existing_invoice_match}")
                        # Dodaj proformę jako opłaconą z kwotami 0
                        proforma_result = add_proforma_as_paid(
                            invoice_data, 
                            invoice_data.get('numer_faktury', ''),
                            existing_invoice_match
                        )
                        
                        if proforma_result and proforma_result.get('success'):
                            return {
                                'success': True,
                                'filename': filename,
                                'data': invoice_data,
                                'type': 'proforma_paid',
                                'message': proforma_result['message'],
                                'lp': proforma_result['lp'],
                                'existing_invoice': existing_invoice_match,
                                'duplicates': [],
                                'proforma_match': None
                            }
                else:
                    # STANDARDOWY MECHANIZM: Faktura szuka proformy
                    logger.info(f"🔍 FAKTURA DODAWANA: Sprawdzam proforma match dla kontrahenta: {invoice_data.get('kontrahent', '')}")
                    
                    proforma_match = detect_proforma_match(
                        invoice_data.get('kontrahent', ''),
                        invoice_data.get('brutto', 0),
                        text,
                        invoice_data.get('data_wystawienia'),  # 🆕 Przekaż datę faktury
                        invoice_data.get('nip', '')  # 🆕 NOWY: Przekaż NIP faktury
                    )
                    
                    if proforma_match:
                        logger.info(f"✅ FAKTURA: Znaleziono proforma match: {proforma_match}")
                
                # 🆕 Archiwizuj plik lokalnie
                archive_source = original_file if original_file else file_path
                
                # 🔍 DEBUG: Co jest w invoice_data przed archiwizacją?
                logger.info(f"💾 ARCHIWIZACJA PRZENIESIONA DO SAVE_V105")
                logger.info(f"  - Kontrahent: '{invoice_data.get('kontrahent', 'BRAK')}'")
                logger.info(f"  - LP: '{invoice_data.get('lp', 'BRAK')}'")
                logger.info(f"  - Brutto: {invoice_data.get('brutto', 0)}")
                
                # 🔧 FIX: Archiwizacja przeniesiona do save_v105 po edycji użytkownika
                # archive_file(archive_source, 'invoice', invoice_data) # USUNIĘTE
                
                # Zachowaj ścieżkę pliku tymczasowego do późniejszej archiwizacji
                invoice_data['temp_file_path'] = file_path
                invoice_data['original_filename'] = filename
                
                # 🐛 DEBUG: Finalne dane przed wysłaniem do frontendu
                
                logger.info(f"🔍 DEBUG - FINALNE DANE DO FRONTENDU:")
                logger.info(f"  - Termin płatności: {invoice_data.get('termin_platnosci', 'BRAK')}")
                logger.info(f"  - NIP: {invoice_data.get('nip', 'BRAK')}")
                logger.info(f"  - Kontrahent: {invoice_data.get('kontrahent', 'BRAK')}")
                logger.info(f"  - Brutto: {invoice_data.get('brutto', 'BRAK')}")
                logger.info(f"  - Proforma match: {proforma_match}")
                
                result = {
                    'success': True,
                    'filename': filename,
                    'type': 'invoice',
                    'data': invoice_data,
                    'duplicates': duplicates,          # 🆕 v1.05
                    'proforma_match': proforma_match,  # 🆕 v1.05
                    'file_path': file_path,            # 🔧 FIX: Poprawne przekazanie path
                    'preview_file': file_path,         # 🆕 Dodajemy preview_file dla batch
                    'temp_files': [file_path] if file_path else [],  # 🆕 Dodajemy temp_files dla batch
                    'is_paragon': is_paragon,          # 🆕 NOWY: Czy to paragon
                    'amount_corrections': invoice_data.get('amount_corrections', []),  # 🆕 NOWY: Komunikaty przeliczeń
                    'document_text': text              # v1.4: Tekst dokumentu dla uczenia
                }
                

                
                return result
                
    except Exception as e:
        logger.error(f"❌ Błąd przetwarzania {filename}: {str(e)}")
        return {
            'success': False,
            'filename': filename,
            'error': str(e),
            'type': 'error'
        }

# ==================== BUSINESS LOGIC ====================


def categorize_expense(kontrahent, przedmiot):
    """Automatyczna kategoryzacja"""
    auto_kategorie = {
        'facebook': 'Media', 'google': 'Media', 'meta': 'Media',
        'orange': 'Media', 'play': 'Media', 'plus': 'Media',
        't-mobile': 'Media', 'netia': 'Media', 'ovh': 'Media',
        'reklama': 'Media', 'advertising': 'Media',
        'czynsz': 'Koszty centrala', 'wynajem': 'Koszty centrala',
        'administracja': 'Koszty centrala', 'energia': 'Koszty centrala',
        'komputer': 'Wyposażenie placówki', 'laptop': 'Wyposażenie placówki',
        'meble': 'Wyposażenie placówki', 'krzesło': 'Wyposażenie placówki',
        'instrument': 'Zakup instrumentu', 'gitara': 'Zakup instrumentu',
        'pianino': 'Zakup instrumentu', 'mikrofon': 'Zakup instrumentu',
        'remont': 'Remont', 'naprawa': 'Remont', 'malowanie': 'Remont',
        'transport': 'Transport', 'paliwo': 'Transport', 'taxi': 'Transport',
        'uber': 'Transport', 'benzyna': 'Transport'
    }
    
    text_to_check = f"{kontrahent} {przedmiot}".lower()
    
    for keyword, kategoria in auto_kategorie.items():
        if keyword in text_to_check:
            return kategoria
    
    return 'Do ustalenia'


def determine_cost_type(kategoria):
    """Określa typ kosztu"""
    stale_koszty = ['media', 'koszty centrala', 'wynagrodzenia centrala']
    
    if kategoria.lower() in [k.lower() for k in stale_koszty]:
        return 'Stały'
    else:
        return 'Zmienny'

# ==================== GOOGLE SHEETS v1.05 🆕 ====================

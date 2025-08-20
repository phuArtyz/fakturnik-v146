# services/google_ai.py - Google Document AI operations
import logging
import os
import re
from datetime import datetime, timedelta

from config.settings import (
    GOOGLE_PROJECT_ID, GOOGLE_LOCATION, GOOGLE_PROCESSOR_ID, 
    GOOGLE_CREDENTIALS_PATH
)
from utils.text_utils import extract_bank_account_number
from services.universal_parser import parse_document_universal

logger = logging.getLogger(__name__)

# === FUNKCJE WYKRYWANIA KOREKTY ===

def detect_correction_invoice(text: str) -> bool:
    """🔧 Wykrywa czy dokument to faktura korygująca"""
    correction_patterns = [
        r'korekta\s+faktury?\s+nr',
        r'faktura\s+korygująca',
        r'nota\s+korekty',
        r'korekta\s+do\s+faktury',
        r'faktura\s+korekta',
        r'correction\s+invoice',
        r'nota\s+korygująca',
        r'dokument\s+korygujący',
        r'storowano|anulowano',
        r'korekta\s*:\s*tak',
        r'typ\s*:\s*korekta'
    ]
    
    text_lower = text.lower()
    
    for pattern in correction_patterns:
        if re.search(pattern, text_lower):
            logger.info(f"🔧 Wykryto wzorzec korekty: {pattern}")
            return True
    
    # Sprawdź czy w tytule/nagłówku jest "KOREKTA"
    if 'korekta' in text_lower[:200]:  # Sprawdź pierwsze 200 znaków
        logger.info("🔧 Wykryto 'korekta' w nagłówku dokumentu")
        return True
        
    return False

def has_negative_amounts(text: str) -> bool:
    """➖ Sprawdza czy w dokumencie są ujemne kwoty"""
    negative_patterns = [
        r'-\s*\d{1,3}(?:[\s.,]\d{3})*(?:[,.]\d{2})?',  # -123,456.78
        r'\(\s*\d{1,3}(?:[\s.,]\d{3})*(?:[,.]\d{2})?\s*\)',  # (123,456.78)
        r'minus\s+\d+',  # minus 123
        r'ujemna\s+kwota',  # ujemna kwota
        r'należność\s+ujemna',  # należność ujemna
        r'zwrot\s+\d+',  # zwrot 123.45
    ]
    
    for pattern in negative_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            logger.info(f"➖ Wykryto wzorzec ujemnej kwoty: {pattern}")
            return True
            
    return False

def detect_correction_invoice_with_number(text: str) -> tuple:
    """🔧 Wykrywa czy dokument to faktura korygująca + wyciąga numer - Google AI version"""
    
    # Wzorce do wyciągnięcia numeru oryginalnej faktury (podobne do Universal Parser)
    original_invoice_patterns = [
        r'korekta\s+(?:do\s+)?faktury?\s+nr[\.:\s]*([A-Z0-9\-/]+)',
        r'korekta\s+faktury?\s+([A-Z0-9\-/]+)',
        r'(?:do|dla)\s+faktury?\s+nr[\.:\s]*([A-Z0-9\-/]+)',
        r'faktura\s+koryguje\s+nr[\.:\s]*([A-Z0-9\-/]+)',
        r'odnosi\s+się\s+do\s+faktury?\s+([A-Z0-9\-/]+)',
        r'oryginalna\s+faktura\s+nr[\.:\s]*([A-Z0-9\-/]+)'
    ]
    
    # Jeśli można wyciągnąć numer, to zdecydowanie korekta
    for pattern in original_invoice_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            original_number = match.group(1).strip()
            logger.info(f"🔧 Google AI: wykryto korektę do faktury {original_number}")
            return True, original_number
    
    # Jeśli nie znaleziono numeru, sprawdź czy to w ogóle korekta (używając istniejącej funkcji)
    is_correction = detect_correction_invoice(text)
    return is_correction, None

# Global variables for AI client
GOOGLE_DOC_AI_AVAILABLE = False
google_client = None

def initialize_google_doc_ai():
    """Inicjalizuje Google Document AI"""
    global GOOGLE_DOC_AI_AVAILABLE, google_client
    
    try:
        if not os.path.exists(GOOGLE_CREDENTIALS_PATH):
            logger.warning(f"❌ Brak credentials: {GOOGLE_CREDENTIALS_PATH}")
            return False
        
        os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = GOOGLE_CREDENTIALS_PATH
        
        from google.cloud import documentai
        
        client_options = {}
        if GOOGLE_LOCATION == "eu":
            client_options = {"api_endpoint": "eu-documentai.googleapis.com"}
        elif GOOGLE_LOCATION == "us":
            client_options = {"api_endpoint": "us-documentai.googleapis.com"}
        
        google_client = documentai.DocumentProcessorServiceClient(client_options=client_options)
        
        logger.info(f"✅ Google Document AI OK!")
        return True
        
    except ImportError:
        logger.error("❌ Brak biblioteki google-cloud-documentai")
        return False
    except Exception as e:
        logger.error(f"❌ Błąd Google Doc AI: {str(e)}")
        return False

GOOGLE_DOC_AI_AVAILABLE = initialize_google_doc_ai()

def extract_with_google_doc_ai(pdf_file, mime_type="application/pdf"):
    """Google Document AI - główna funkcja
    
    Args:
        pdf_file: File object to process
        mime_type: MIME type (default: application/pdf, obsługuje też: image/jpeg, image/png)
    """
    try:
        if not GOOGLE_DOC_AI_AVAILABLE or google_client is None:
            return None, None
            
        logger.info("🔥 Google Document AI...")
        
        pdf_file.seek(0)
        pdf_bytes = pdf_file.read()
        
        from google.cloud import documentai
        
        processor_name = google_client.processor_path(
            GOOGLE_PROJECT_ID, GOOGLE_LOCATION, GOOGLE_PROCESSOR_ID
        )
        
        raw_document = documentai.RawDocument(
            content=pdf_bytes,
            mime_type=mime_type
        )
        
        request = documentai.ProcessRequest(
            name=processor_name,
            raw_document=raw_document
        )
        
        result = google_client.process_document(request=request)
        document = result.document
        
        logger.info(f"✅ Google AI: {len(document.text)} znaków, {len(document.entities)} entities")
        
        full_text = document.text
        invoice_data = {}
        
        # 🚫 KRYTYCZNE: Lista naszych NIP-ów (NIGDY nie używać jako NIP sprzedawcy)
        OUR_NIPS = ["9552406035", "955-240-60-35", "955 240 60 35"]
        
        for entity in document.entities:
            entity_type = entity.type_
            mention_text = entity.mention_text.strip() if entity.mention_text else ""
            
            if not mention_text:
                continue
            
            if entity_type == "invoice_date":
                try:
                    for fmt in ['%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y', '%d-%m-%Y']:
                        try:
                            parsed_date = datetime.strptime(mention_text, fmt)
                            invoice_data["data_wystawienia"] = parsed_date.strftime('%Y-%m-%d')
                            break
                        except ValueError:
                            continue
                except Exception:
                    pass
            
            elif entity_type == "invoice_id":
                invoice_data["numer_faktury"] = mention_text
            
            elif entity_type == "supplier_name":
                # 🔧 FIX: Odrzuć złe wartości jak "Nabywca:"
                if mention_text and len(mention_text) > 3 and mention_text.lower() not in ['nabywca:', 'nabywca', 'sprzedawca:', 'sprzedawca']:
                    invoice_data["kontrahent"] = mention_text
                else:
                    logger.warning(f"🚫 ODRZUCAM kontrahenta: '{mention_text}' - to etykieta, nie nazwa!")
            
            elif entity_type == "supplier_tax_id":
                nip = re.sub(r'[^0-9]', '', mention_text)
                
                # 🚫 KRYTYCZNE: Sprawdź czy to nie nasz NIP
                is_our_nip = any(nip == our_nip.replace('-', '').replace(' ', '') for our_nip in OUR_NIPS)
                
                if is_our_nip:
                    logger.warning(f"🚫 Google AI supplier_tax_id = nasz NIP - ODRZUCONO")
                elif len(nip) == 10 and nip.isdigit():
                    invoice_data["nip"] = nip
            
            elif entity_type == "receiver_tax_id":
                # Google AI często myli role - receiver może być sprzedawcą!
                nip = re.sub(r'[^0-9]', '', mention_text)
                
                # 🚫 KRYTYCZNE: Sprawdź czy to nie nasz NIP
                is_our_nip = any(nip == our_nip.replace('-', '').replace(' ', '') for our_nip in OUR_NIPS)
                
                if is_our_nip:
                    logger.warning(f"🚫 ODRZUCAM receiver_tax_id - to NASZ NIP: {nip}")
                elif len(nip) == 10 and nip.isdigit():
                    # Użyj tylko jeśli nie mamy już NIP sprzedawcy
                    if "nip" not in invoice_data or len(invoice_data.get("nip", "")) != 10:
                        invoice_data["nip"] = nip
                        logger.info(f"✅ Używam receiver_tax_id jako NIP sprzedawcy: {nip}")
            
            elif entity_type == "total_amount":
                amount_val = parse_amount_with_spaces(mention_text)
                if amount_val:
                    invoice_data["brutto"] = amount_val
            
            elif entity_type == "net_amount":
                amount_val = parse_amount_with_spaces(mention_text)
                if amount_val:
                    invoice_data["kwota_netto"] = amount_val
            
            elif entity_type == "total_tax_amount":
                amount_val = parse_amount_with_spaces(mention_text)
                if amount_val:
                    invoice_data["vat"] = amount_val
            
            elif entity_type == "due_date" or entity_type == "payment_due_date":
                try:
                    for fmt in ['%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y', '%d-%m-%Y']:
                        try:
                            parsed_date = datetime.strptime(mention_text, fmt)
                            invoice_data["termin_platnosci"] = parsed_date.strftime('%Y-%m-%d')
                            break
                        except ValueError:
                            continue
                except Exception:
                    pass
        
        # FALLBACK dla NIP (regex)
        if "nip" not in invoice_data or len(invoice_data.get("nip", "")) != 10:
            supplier_nip = extract_supplier_nip_from_text(full_text)
            if supplier_nip:
                invoice_data["nip"] = supplier_nip
                logger.info(f"✅ NIP przez regex: {supplier_nip}")
        
        # FALLBACK dla kontrahenta (regex)
        if "kontrahent" not in invoice_data or len(invoice_data.get("kontrahent", "")) < 5:
            supplier_name = extract_supplier_name_from_text(full_text)
            if supplier_name:
                invoice_data["kontrahent"] = supplier_name
                logger.info(f"✅ Kontrahent przez regex: {supplier_name}")
        
        # 🔧 ENHANCED v1.46: Użyj ulepszonej funkcji extract_summary_amounts
        if not all(key in invoice_data for key in ["kwota_netto", "vat", "brutto"]):
            try:
                from services.enhanced_amount_extractor import extract_summary_amounts
                enhanced_result = extract_summary_amounts(full_text)
                
                if enhanced_result['confidence'] >= 0.70:
                    invoice_data["kwota_netto"] = enhanced_result['kwota_netto']
                    invoice_data["vat"] = enhanced_result['vat']
                    invoice_data["brutto"] = enhanced_result['brutto']
                    logger.info(f"🎯 Google AI: Używam extract_summary_amounts (confidence: {enhanced_result['confidence']:.2f})")
                else:
                    logger.info("🔄 Google AI: Enhanced extractor - niska pewność, próbuję legacy patterns...")
            except Exception as e:
                logger.warning(f"⚠️ Google AI: Enhanced amount extractor failed: {e}")
        
        # FALLBACK dla kwot - specjalny pattern dla tej faktury
        if not all(key in invoice_data for key in ["kwota_netto", "vat", "brutto"]):
            
            # 🆕 NAPRAWIONY PATTERN dla PKS - RAZEM sekcja z formatem "15 778.84"
            # Format: "RAZEM    15 778.84    3,629.13 |    19 407.97 |"
            pks_razem_pattern = r'RAZEM\s+([0-9]{1,3}(?:\s[0-9]{3})*\.?[0-9]{2})\s+([0-9]{1,3}(?:,[0-9]{3})*\.?[0-9]{2})\s*\|?\s*([0-9]{1,3}(?:\s[0-9]{3})*\.?[0-9]{2})'
            match = re.search(pks_razem_pattern, full_text)
            
            if match:
                netto_str = match.group(1).replace(' ', '')  # "15778.84"
                vat_str = match.group(2).replace(',', '')    # "3629.13" 
                brutto_str = match.group(3).replace(' ', '') # "19407.97"
                
                try:
                    netto_val = float(netto_str)
                    vat_val = float(vat_str)
                    brutto_val = float(brutto_str)
                    
                    invoice_data["kwota_netto"] = netto_val
                    invoice_data["vat"] = vat_val
                    invoice_data["brutto"] = brutto_val
                    
                    logger.info(f"✅ PKS kwoty rozpoznane: netto={netto_val}, VAT={vat_val}, brutto={brutto_val}")
                except ValueError as e:
                    logger.error(f"❌ PKS parse error: {e}")
            
            # Fallback - starszy pattern dla pipe format
            elif not match:
                table_amounts_pattern = r'\|\s*([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})\s*\|\s*([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})\s*\|\s*([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})\s*\|'
                match = re.search(table_amounts_pattern, full_text)
            
                if match:
                    try:
                        amount1 = float(match.group(1).replace(',', ''))
                        amount2 = float(match.group(2).replace(',', ''))
                        amount3 = float(match.group(3).replace(',', ''))
                    except ValueError as e:
                        logger.error(f"❌ Table amounts parse error: {e}")
                        pass  # Skip this parsing attempt
                    else:
                        # Sortuj: najmniejsza = VAT, środkowa = netto, największa = brutto
                        amounts = sorted([amount1, amount2, amount3])
                        invoice_data["vat"] = amounts[0]
                        invoice_data["kwota_netto"] = amounts[1]
                        invoice_data["brutto"] = amounts[2]
                        
                        logger.info(f"✅ Fallback pipe pattern: netto={amounts[1]}, VAT={amounts[0]}, brutto={amounts[2]}")
            
            # Pattern dla trzech kwot obok siebie: "1 963,75  451,66   2 415,41" (jeszcze jeden fallback)
            if not all(key in invoice_data for key in ["kwota_netto", "vat", "brutto"]):
                three_amounts_pattern = r'([0-9]{1,3}(?:\s[0-9]{3})*,[0-9]{2})\s+([0-9]{1,3}(?:\s[0-9]{3})*,[0-9]{2})\s+([0-9]{1,3}(?:\s[0-9]{3})*,[0-9]{2})'
                match = re.search(three_amounts_pattern, full_text)
                
                if match:
                    try:
                        amount1 = float(match.group(1).replace(' ', '').replace(',', '.'))
                        amount2 = float(match.group(2).replace(' ', '').replace(',', '.'))
                        amount3 = float(match.group(3).replace(' ', '').replace(',', '.'))
                    except ValueError as e:
                        logger.error(f"❌ Three amounts parse error: {e}")
                        pass  # Skip this parsing attempt
                    else:
                        # Sortuj: najmniejsza = VAT, środkowa = netto, największa = brutto
                        amounts = sorted([amount1, amount2, amount3])
                        invoice_data["vat"] = amounts[0]
                        invoice_data["kwota_netto"] = amounts[1]
                        invoice_data["brutto"] = amounts[2]
                        
                        logger.info(f"✅ Kwoty z regex: netto={amounts[1]}, VAT={amounts[0]}, brutto={amounts[2]}")
        
        # FALLBACK dla terminu płatności
        if "termin_platnosci" not in invoice_data:
            # Dla tej faktury: "08.07.2025"
            payment_date = extract_payment_due_date_from_text(full_text)
            if payment_date:
                invoice_data["termin_platnosci"] = payment_date
                logger.info(f"✅ Termin płatności przez regex: {payment_date}")
        
        # Szukaj numeru konta
        account_number = extract_bank_account_number(full_text)
        if account_number:
            invoice_data["numer_konta"] = account_number
        
        # 🆕 UNIVERSAL PARSER FALLBACK Z PAMIĘCIĄ
        if not all(key in invoice_data and invoice_data[key] for key in ['kontrahent', 'nip', 'brutto']):
            logger.info("🤖 Używam Universal Parser v1.2 z pamięcią")
            universal_result = parse_document_universal(full_text, invoice_data)
            
            # Użyj wyników universal parser dla brakujących pól
            for field in ['kontrahent', 'nip', 'kwota_netto', 'vat', 'brutto', 'termin_platnosci', 'numer', 'typ']:
                if field not in invoice_data or not invoice_data.get(field):
                    if universal_result.get(field):
                        invoice_data[field] = universal_result[field]
                        logger.info(f"🤖 Universal Parser → {field}: {universal_result[field]}")
            
            # 🔧 SERENA FIX: Copy suggestions from universal parser for categories/locations
            if universal_result.get('sugestie'):
                invoice_data['sugestie'] = universal_result['sugestie']
                logger.info(f"💡 Universal Parser → sugestie: {universal_result['sugestie']}")
            
            # 🆕 WYKRYWANIE KOREKTY - automatyczne rozpoznawanie faktur korygujących
            is_correction_google, original_number_google = detect_correction_invoice_with_number(full_text)
            if is_correction_google:
                invoice_data['typ'] = 'Korekta'
                logger.info("🔧 Automatycznie wykryto: Faktura korekta!")
                if original_number_google:
                    invoice_data['original_invoice_number'] = original_number_google
                    logger.info(f"📋 Google AI: Odnosi się do faktury {original_number_google}")
                
                # Jeśli są ujemne kwoty, oznacz to
                if has_negative_amounts(full_text):
                    logger.info("➖ Wykryto kwoty ujemne w korekcie")
                
                # 🆕 WALIDACJA KOREKTY - napraw błędne matematyki
                netto = invoice_data.get('kwota_netto', 0)
                vat = invoice_data.get('vat', 0)
                brutto = invoice_data.get('brutto', 0)
                
                if isinstance(netto, (int, float)) and isinstance(vat, (int, float)) and isinstance(brutto, (int, float)):
                    if netto < 0 and vat < 0 and brutto > 0:
                        calculated_brutto = netto + vat
                        logger.warning(f"🔧 GOOGLE AI KOREKTA FIX: Brutto {brutto} → {calculated_brutto}")
                        invoice_data['brutto'] = calculated_brutto
            
            # Jeśli universal parser znalazł wszystko, loguj sukces
            if all(invoice_data.get(key) for key in ['kontrahent', 'brutto']):
                logger.info("✅ Universal Parser rozpoznał dokument!")
            
            # Dodaj sugestie jeśli są
            if 'sugestie' in universal_result:
                invoice_data['sugestie'] = universal_result['sugestie']
                logger.info(f"💡 Sugestie dla {invoice_data.get('kontrahent')}: {universal_result['sugestie']}")
        
        # Sprawdź sugestie także dla Google AI results
        elif invoice_data.get('kontrahent'):
            from services.universal_parser import get_contractor_defaults
            defaults = get_contractor_defaults(invoice_data['kontrahent'])
            if defaults.get('suggested'):
                invoice_data['sugestie'] = defaults
                logger.info(f"💡 Sugestie z pamięci: {defaults}")
        
        # 🆕 Dla rachunków bez VAT - specjalne traktowanie
        if full_text and 'zwolniony' in full_text.lower() and 'vat' in full_text.lower():
            logger.info("📄 Wykryto rachunek bez VAT")
            if invoice_data.get('brutto', 0) > 0 and invoice_data.get('vat', 0) == 0:
                invoice_data['kwota_netto'] = invoice_data['brutto']
                invoice_data['typ'] = 'Rachunek'
        
        logger.info(f"Końcowe dane - Kontrahent: {invoice_data.get('kontrahent', 'BRAK')}, NIP: {invoice_data.get('nip', 'BRAK')}, Brutto: {invoice_data.get('brutto', 'BRAK')}")
        
        return full_text, invoice_data
        
    except Exception as e:
        error_msg = str(e)
        
        # Sprawdź konkretne błędy Google API
        if "BILLING_DISABLED" in error_msg:
            logger.error(f"💳 BRAK PŁATNOŚCI: Google Document AI wymaga włączonego billingu!")
            logger.error(f"💳 Przejdź do: https://console.developers.google.com/billing")
            return None, {"error": "Google Document AI wymaga płatnego konta. Włącz billing w Google Cloud Console."}
        elif "403" in error_msg:
            logger.error(f"🚫 BRAK DOSTĘPU: {error_msg}")
            return None, {"error": "Brak dostępu do Google Document AI. Sprawdź uprawnienia."}
        elif "quota" in error_msg.lower():
            logger.error(f"📦 LIMIT: Przekroczono limit Google Document AI")
            return None, {"error": "Przekroczono limit zapytań Google Document AI."}
        else:
            logger.error(f"❌ Błąd Google Doc AI: {error_msg}")
            return None, {"error": f"Błąd Google Document AI: {error_msg[:100]}"}

def parse_amount_with_spaces(text):
    """🔧 NAPRAWKA: Parsuje kwoty z formatem '1 963,75' (spacje + przecinek) + obsługa ujemnych"""
    try:
        if not text:
            return None
        
        # ➖ OBSŁUGA KWOT UJEMNYCH
        is_negative = False
        original_text = text.strip()
        
        # 🔧 SERENA FIX: Clean newlines and whitespace that break parsing
        text = re.sub(r'\s+', ' ', text.strip())  # Replace all whitespace (including \n) with single space
        logger.info(f"🔧 SERENA: After whitespace cleanup: '{text}'")
        
        # Sprawdź różne formaty ujemnych kwot
        if (original_text.startswith('-') or original_text.startswith('−') or 
            original_text.startswith('(') and original_text.endswith(')') or
            'minus' in original_text.lower()):
            is_negative = True
            # Usuń znaki ujemności
            text = text.replace('-', '').replace('−', '').replace('(', '').replace(')', '')
            text = re.sub(r'minus\s*', '', text, flags=re.IGNORECASE)
        
        # 🔧 SERENA FIX: Handle malformed amounts like "1 125.00" or "1\n125.00" (space/newline in wrong place)
        # First, normalize spaces around digits (including newlines from previous cleanup)
        text = re.sub(r'(\d)\s+(\d)', r'\1\2', text)  # Remove spaces between digits: "1 125.00" → "1125.00"
        logger.info(f"🔧 SERENA: After digit space cleanup: '{text}'")
        
        # Usuń wszystko poza cyframi, spacjami, kropkami i przecinkami
        clean = re.sub(r'[^0-9., ]', '', text.strip())
        
        # Format polski ze spacjami: "1 963,75" → "1963.75"
        if ' ' in clean and ',' in clean:
            amount_final = clean.replace(' ', '').replace(',', '.')
        
        # Format europejski: "1.963,75" → "1963.75"
        elif '.' in clean and ',' in clean:
            parts = clean.split(',')
            if len(parts) == 2:
                integer_part = parts[0].replace('.', '')
                decimal_part = parts[1][:2]
                amount_final = f"{integer_part}.{decimal_part}"
            else:
                amount_final = clean.replace('.', '').replace(',', '.')
        
        # Format polski prosty: "1963,75" → "1963.75"
        elif ',' in clean and '.' not in clean:
            amount_final = clean.replace(',', '.')
        
        # Format US: "1963.75"
        else:
            amount_final = clean.replace(' ', '')
        
        if amount_final:
            try:
                val = float(amount_final)
            except ValueError as e:
                logger.error(f"❌ Cannot convert to float: '{amount_final}' from original text: '{original_text}'")
                return None
            if 0 < val < 1000000:  # Sensowny zakres
                # ➖ Zastosuj znak ujemny jeśli wykryto
                result = -val if is_negative else val
                if is_negative:
                    logger.info(f"➖ Parsed negative amount: {original_text} → {result}")
                return result
        
        return None
        
    except (ValueError, IndexError) as e:
        logger.error(f"❌ SERENA: Amount parsing error for '{original_text}': {e}")
        logger.error(f"🔍 SERENA: Cleaned amount was: '{amount_final if 'amount_final' in locals() else 'N/A'}'")
        return None

def extract_supplier_nip_from_text(text):
    """🔧 NAPRAWKA: Szuka NIP sprzedawcy z obsługą formatów ze spacjami"""
    try:
        
        # 🚫 KRYTYCZNE: Lista naszych NIP-ów
        OUR_NIPS = ["9552406035", "955-240-60-35", "955 240 60 35"]
        
        # Wzorce dla NIP ze spacjami (jak w tej fakturze: "634 26 63 356")
        patterns = [
            # 🆕 NOWY PATTERN dla PKS z myślnikami
            r'NIP[:\s]*([0-9]{3}-[0-9]{2}-[0-9]{2}-[0-9]{3})',       # "852-00-13-697"
            r'NIP[:\s]*([0-9]{3}\s+[0-9]{2}\s+[0-9]{2}\s+[0-9]{3})',  # "634 26 63 356"
            r'NIP[:\s]*([0-9]{3}-[0-9]{3}-[0-9]{2}-[0-9]{2})',       # "634-26-63-356"
            r'NIP[:\s]*([0-9]{10})',                                  # "6342663356"
            
            # Kontekstowe - w sekcji sprzedawcy
            r'Sprzedawca[\s\S]{0,200}NIP[:\s]*([0-9]{3}-[0-9]{2}-[0-9]{2}-[0-9]{3})',
            r'Sprzedawca[\s\S]{0,200}NIP[:\s]*([0-9]{3}\s+[0-9]{2}\s+[0-9]{2}\s+[0-9]{3})',
            r'Sprzedawca[\s\S]{0,200}NIP[:\s]*([0-9]{10})',
        ]
        
        # Szukaj tylko przed sekcją "Nabywca"
        text_before_nabywca = text.split('Nabywca')[0] if 'Nabywca' in text else text
        
        for i, pattern in enumerate(patterns):
            match = re.search(pattern, text_before_nabywca, re.IGNORECASE)
            if match:
                nip_raw = match.group(1)
                nip_clean = re.sub(r'[^0-9]', '', nip_raw)
                
                # 🚫 KRYTYCZNE: Sprawdź czy to nie nasz NIP
                is_our_nip = any(nip_clean == our_nip.replace('-', '').replace(' ', '') for our_nip in OUR_NIPS)
                
                if is_our_nip:
                    logger.warning(f"🚫 ODRZUCAM - to NASZ NIP: {nip_clean}")
                    continue
                
                if len(nip_clean) == 10:
                    logger.info(f"✅ NIP sprzedawcy OK: {nip_clean}")
                    return nip_clean
        
        return None
        
    except Exception as e:
        logger.error(f"❌ Błąd extract NIP: {e}")
        return None

def extract_supplier_name_from_text(text):
    """🔧 NAPRAWKA: Szuka nazwy sprzedawcy z obsługą wspólnot + PKS"""
    try:
        
        patterns = [
            # 🆕 NAPRAWIONY PATTERN dla PKS - linia między SPRZEDAWCA: a NABYWCA:
            r'SPRZEDAWCA:\s*\n\s*NABYWCA:\s*\n\s*([^\n]+?)(?=\n)',
            # Oryginalny pattern - myślniki
            r'SPRZEDAWCA:\s*\n\s*-+\s*\n\s*([^\n]+?)(?=\n|$)',
            r'SPRZEDAWCA:\s*\n\s*([^\n]+?)(?=\n.*NIP|\n.*ul\.|\n.*[0-9])',
            
            # Dla wspólnot - pełna nazwa z cudzysłowami  
            r'Sprzedawca:\s*\n\s*([^\n]+„[^\n]+"[^\n]*)',  # "Wspólnota... „Przy Rondzie""
            r'(Wspólnota\s+Nieruchomości\s+Użytkowych[^\n]*„[^"]+")[^\n]*',
            
            # Standardowe wzorce
            r'Sprzedawca:\s*\n\s*([^\n]+?)(?=\n|ul\.|NIP)',
            r'Sprzedawca[\s\n]*([A-ZĄĆĘŁŃÓŚŹŻ][^\n]+?)(?=\n.*ul\.|\n.*NIP)',
        ]
        
        # Szukaj w pierwszej połowie dokumentu (przed "Nabywca")
        text_first_half = text.split('Nabywca')[0] if 'Nabywca' in text else text[:len(text)//2]
        
        for i, pattern in enumerate(patterns):
            match = re.search(pattern, text_first_half, re.IGNORECASE | re.MULTILINE | re.DOTALL)
            if match:
                name_raw = match.group(1).strip()
                name_clean = ' '.join(name_raw.split())  # Normalize whitespace
                
                # Filtruj nonsensowne rezultaty
                if (len(name_clean) > 5 and 
                    len(name_clean) < 100 and
                    'bankowego' not in name_clean.lower() and
                    'rachunku' not in name_clean.lower()):
                    
                    logger.info(f"✅ Kontrahent znaleziony: '{name_clean}'")
                    return name_clean
        
        return None
        
    except Exception as e:
        logger.error(f"❌ Błąd extract name: {e}")
        return None

def extract_payment_due_date_from_text(text):
    """🔧 NAPRAWKA: Szuka terminu płatności z obsługą formatów DD.MM.YYYY"""
    try:
        
        patterns = [
            # 🆕 NAPRAWIONY dla PKS - "zaplaty" bez polskich znaków
            r'Termin zaplaty[:\s]*([0-9]{2}\.[0-9]{2}\.[0-9]{4})',
            r'termin zaplaty[:\s]*([0-9]{2}\.[0-9]{2}\.[0-9]{4})',
            # Oryginalne patterns
            r'Termin płatności[:\s]*([0-9]{2}\.[0-9]{2}\.[0-9]{4})',
            r'termin płatności[:\s]*([0-9]{2}\.[0-9]{2}\.[0-9]{4})', 
            r'Due date[:\s]*([0-9]{2}\.[0-9]{2}\.[0-9]{4})',
            r'przelew[\s\S]{0,50}([0-9]{2}\.[0-9]{2}\.[0-9]{4})',  # "przelew ... 10.07.2025"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                date_str = match.group(1)
                try:
                    # Konwertuj DD.MM.YYYY na YYYY-MM-DD
                    date_obj = datetime.strptime(date_str, '%d.%m.%Y')
                    converted_date = date_obj.strftime('%Y-%m-%d')
                    logger.info(f"✅ Termin płatności: {date_str} → {converted_date}")
                    return converted_date
                except ValueError:
                    continue
        
        return None
        
    except Exception as e:
        logger.error(f"❌ Błąd extract payment date: {e}")
        return None

# services/openai_service.py - OpenAI operations
import logging
import json
import re
from openai import OpenAI

from config.settings import OPENAI_API_KEY
from utils.text_utils import extract_bank_account_number
from services.currency_service import detect_currency_from_text, get_exchange_rate

logger = logging.getLogger(__name__)
openai_client = OpenAI(api_key=OPENAI_API_KEY)

def generate_smart_description_with_ai(text, line_items=""):
    """OpenAI generuje opis przedmiotu"""
    try:
        prompt = f"""Wygeneruj krótki opis przedmiotu faktury (max 50 znaków):
        TEKST: {text[:1000]}
        POZYCJE: {line_items[:300]}
        Zwróć TYLKO opis:"""
        
        response = openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=50,
            temperature=0.1
        )
        
        description = response.choices[0].message.content.strip()
        if len(description) > 50:
            description = description[:47] + "..."
            
        return description
        
    except Exception as e:
        logger.error(f"❌ Błąd OpenAI opisu: {str(e)}")
        return "Usługi/towary"

def analyze_invoice_with_ai(text):
    """OpenAI fallback - pełna analiza"""
    try:
        prompt = f"""🔧 FIX: Analizujesz polską fakturę. UWAGA - wyciągnij dane SPRZEDAWCY (nie nabywcy!):
        
        INSTRUKCJE:
        - kontrahent = NAZWA SPRZEDAWCY (firma która wystawia fakturę)
        - nip = NIP SPRZEDAWCY (może być z prefiksem PL)
        - kwoty: upewnij się że brutto > netto i brutto > vat
        - termin płatności szukaj jako "Termin płatności", "Due date"
        
        Zwróć JSON:
        {{
            "data_wystawienia": "YYYY-MM-DD z faktury",
            "numer_faktury": "dokładny numer z nagłówka faktury",
            "kontrahent": "PEŁNA NAZWA SPRZEDAWCY (nie nabywcy!)",
            "nip": "10 cyfr NIP sprzedawcy (usuń PL jeśli jest)",
            "przedmiot": "krótki opis towaru/usługi z faktury (max 50 znaków)",
            "kwota_netto": "liczba netto (mniejsza od brutto)",
            "vat": "kwota VAT",
            "brutto": "kwota brutto (największa)",
            "numer_konta": "numer konta sprzedawcy",
            "termin_platnosci": "YYYY-MM-DD terminu płatności lub null"
        }}
        
        TEKST FAKTURY:
        {text[:1500]}"""
        
        response = openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=400,
            temperature=0.1
        )
        
        result = response.choices[0].message.content.strip()
        
        if result.startswith('```json'):
            result = result[7:]
        if result.endswith('```'):
            result = result[:-3]
        
        if '{' in result and '}' in result:
            start = result.find('{')
            end = result.rfind('}') + 1
            result = result[start:end]
        
        parsed_result = json.loads(result)


        if 'nip' in parsed_result and parsed_result['nip']:
            parsed_result['nip'] = re.sub(r'[^0-9]', '', str(parsed_result['nip']))
            if len(parsed_result['nip']) != 10:
                parsed_result['nip'] = 'Do uzupełnienia'
            else:
                # 🚫 KRYTYCZNE: Lista naszych NIP-ów (NIGDY nie używać jako NIP sprzedawcy)
                OUR_NIPS = ["9552406035", "955-240-60-35", "955 240 60 35"]
                
                # Sprawdź czy to nie nasz NIP
                nip_clean = parsed_result["nip"]
                is_our_nip = any(nip_clean == our_nip.replace("-", "").replace(" ", "") for our_nip in OUR_NIPS)
                
                if is_our_nip:
                    logger.warning(f"🚫 ODRZUCAM OpenAI NIP - to NASZ NIP: {nip_clean}")
                # Sprawdź czy to nie nasza firma lub rachunek kadrowy
                kontrahent = parsed_result.get("kontrahent", "")
                if "Artyz" in kontrahent:
                    # Sprawdź czy to rachunek kadrowy (zawiera imię i nazwisko)
                    import re
                    has_person_name = bool(re.search(r"[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+\s+[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+", kontrahent))
                    rachunek_kadrowy = "rachunek" in text.lower() and has_person_name
                    
                    if rachunek_kadrowy:
                        # Wyciągnij imię i nazwisko zamiast nazwy firmy
                        name_match = re.search(r"([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+\s+[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)", kontrahent)
                        if name_match:
                            parsed_result["kontrahent"] = name_match.group(1)
                            logger.info(f"📝 Rachunek kadrowy - wyciągnięto imię: {name_match.group(1)}")
                        else:
                            parsed_result["kontrahent"] = "Do uzupełnienia - sprawdź imię i nazwisko"
                    else:
                        logger.warning(f"🚫 ODRZUCAM fakturę - to NASZA FIRMA: {kontrahent}")
                        parsed_result["kontrahent"] = "Do uzupełnienia - nasze faktury kosztowe"
                    parsed_result["nip"] = "Do uzupełnienia"
                else:
                    logger.info(f"✅ OpenAI NIP sprzedawcy OK: {nip_clean}")
        if not parsed_result.get('numer_konta'):
            account_number = extract_bank_account_number(text)
            if account_number:
                parsed_result['numer_konta'] = account_number
        
        # 🆕 FALLBACK: Szukaj terminu płatności jeśli OpenAI nie znalazł
        if not parsed_result.get('termin_platnosci'):
            from services.google_ai import extract_payment_due_date_from_text
            payment_due = extract_payment_due_date_from_text(text)
            if payment_due:
                parsed_result['termin_platnosci'] = payment_due
                logger.info(f"✅ OpenAI fallback: termin płatności {payment_due}")
        
        # 🆕 AUTO-SET: Dodaj data_dodania jako bieżącą datę (dla consistency z upload)
        from datetime import datetime
        parsed_result['data_dodania'] = datetime.now().strftime('%Y-%m-%d')
        # Define amount fields for processing
        amount_fields = ["kwota_netto", "vat", "brutto"]

        # Currency detection (no auto-conversion)
        detected_currency = detect_currency_from_text(text)
        if detected_currency and detected_currency != "PLN":
            logger.info(f"Detected foreign currency: {detected_currency}")
            # Store currency info for modal decision
            parsed_result["detected_currency"] = detected_currency
            parsed_result["original_amounts"] = {
                "kwota_netto": parsed_result.get("kwota_netto"),
                "vat": parsed_result.get("vat"),
                "brutto": parsed_result.get("brutto")
            }
            parsed_result["needs_currency_confirmation"] = True
        else:
            parsed_result["detected_currency"] = "PLN"
            parsed_result["needs_currency_confirmation"] = False
        
        # 🆕 FALLBACK: Jeśli przedmiot jest pusty lub nieprawidłowy, użyj domyślnego
        if not parsed_result.get('przedmiot') or len(str(parsed_result.get('przedmiot', '')).strip()) < 3:
            parsed_result['przedmiot'] = 'Usługi/towary'
            logger.info(f"✅ OpenAI fallback: przedmiot = 'Usługi/towary'")
        # 🆕 AMOUNT PARSING: Usuń "zł" i zamień przecinek na kropkę dla kwot
        amount_fields = ["kwota_netto", "vat", "brutto"]
        for field in amount_fields:
            if field in parsed_result and parsed_result[field]:
                # Usuń "zł", spacje i zamień przecinek na kropkę
                amount_str = str(parsed_result[field])
                amount_str = amount_str.replace(" zł", "").replace("zł", "").replace(" ", "").replace(",", ".")
                try:
                    parsed_result[field] = float(amount_str)
                    logger.info(f"✅ Parsed amount {field}: {parsed_result[field]}")
                except (ValueError, TypeError):
                    logger.warning(f"⚠️ Failed to parse amount {field}: {amount_str}")
                    parsed_result[field] = 0.0
        
        return parsed_result
        
    except Exception as e:
        logger.error(f"❌ Błąd OpenAI: {str(e)}")
        return None

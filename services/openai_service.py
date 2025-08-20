# services/openai_service.py - OpenAI operations
import logging
import json
import re
from openai import OpenAI

from config.settings import OPENAI_API_KEY
from utils.text_utils import extract_bank_account_number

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
        prompt = f"""🔧 FIX: Analizujesz polską fakturę. KLUCZOWE: wyciągnij kwoty z sekcji PODSUMOWANIA!

        INSTRUKCJE PRIORYTETOWE:
        1. NAJPIERW szukaj kwot w sekcjach: "RAZEM", "SUMA", "DO ZAPŁATY", "PODSUMOWANIE"
        2. Ignoruj kwoty z pierwszych pozycji faktury - one nie pokazują całości
        3. kontrahent = NAZWA SPRZEDAWCY (firma która wystawia fakturę, nie nabywcy!)
        4. nip = NIP SPRZEDAWCY (może być z prefiksem PL)
        5. kwoty: ZAWSZE brutto > netto i brutto > vat

        PRIORYTET KWOT:
        - Sekcja "RAZEM" / "DO ZAPŁATY" = najwyższa pewność
        - Tabele z trzema kwotami (netto|vat|brutto) = wysoka pewność  
        - Pojedyncze pozycje faktury = niska pewność (ostatnia opcja)
        - termin płatności szukaj jako "Termin płatności", "Due date"
        
        Zwróć JSON:
        {{
            "data_wystawienia": "YYYY-MM-DD z faktury",
            "numer_faktury": "dokładny numer z nagłówka faktury",
            "kontrahent": "PEŁNA NAZWA SPRZEDAWCY (nie nabywcy!)",
            "nip": "10 cyfr NIP sprzedawcy (usuń PL jeśli jest)",
            "przedmiot": "krótki opis towaru/usługi z faktury (max 50 znaków)",
            "kwota_netto": "liczba netto z SEKCJI PODSUMOWANIA (mniejsza od brutto)",
            "vat": "kwota VAT z SEKCJI PODSUMOWANIA",
            "brutto": "kwota brutto z SEKCJI PODSUMOWANIA (największa)",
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
        
        # 🚀 SERENA FIX: Better error handling for invalid JSON from OpenAI
        try:
            if not result.strip():
                logger.error("❌ Empty response from OpenAI")
                return None
                
            parsed_result = json.loads(result)
            
            # Basic validation - ensure we have at least a kontrahent
            if not parsed_result or not isinstance(parsed_result, dict):
                logger.error("❌ Invalid response format from OpenAI")
                return None
                
            if not parsed_result.get('kontrahent'):
                logger.warning("⚠️ No kontrahent in OpenAI response, might be low-quality OCR")
                # Don't fail immediately - could be a paragon with minimal data
                
        except json.JSONDecodeError as e:
            logger.error(f"❌ Błąd OpenAI JSON parsing: {e}")
            logger.error(f"❌ Raw OpenAI response: '{result[:200]}...'")
            return None
        except Exception as e:
            logger.error(f"❌ Błąd OpenAI processing: {e}")
            return None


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
        
        # 🚀 SERENA FIX: Check if this is a paragon and auto-configure
        from processors.invoice_processor import detect_paragon
        is_paragon = detect_paragon(text)
        
        if is_paragon:
            logger.info("🚀 SERENA: OpenAI detected paragon - setting auto-config")
            parsed_result['typ'] = 'Paragon'  # 🚀 SERENA: Use 'Paragon' as defined in system_memory.py
            parsed_result['is_paragon'] = True
            parsed_result['status_platnosci'] = 'Opłacona'  # Auto-mark as paid
            parsed_result['termin_platnosci'] = ''          # Clear payment terms
            parsed_result['numer_konta'] = ''               # Clear bank account
            # Set default categories for receipts
            parsed_result['kategoria'] = parsed_result.get('kategoria', 'Koszty centrala')
            parsed_result['typ_kosztu'] = parsed_result.get('typ_kosztu', 'Zmienny')
            parsed_result['lokal'] = parsed_result.get('lokal', 'CENTRALA')
        else:
            parsed_result['is_paragon'] = False

        # 🆕 AUTO-SET: Dodaj data_dodania jako bieżącą datę (dla consistency z upload)
        from datetime import datetime
        parsed_result['data_dodania'] = datetime.now().strftime('%Y-%m-%d')
        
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

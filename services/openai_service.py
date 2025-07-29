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
        
        return parsed_result
        
    except Exception as e:
        logger.error(f"❌ Błąd OpenAI: {str(e)}")
        return None

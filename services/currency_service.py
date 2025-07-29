# services/currency_service.py
# 🆕 v1.05 SYSTEM WALUT 💱
# Obsługa NBP API, konwersje walut, cache

import logging
import re
import json
import os
import requests
from datetime import datetime, timedelta
from config.settings import (
    SUPPORTED_CURRENCIES, NBP_API_URL, CURRENCY_CACHE_FILE
)

logger = logging.getLogger(__name__)

def detect_currency_from_text(text):
    """🆕 v1.05 - Wykrywa walutę z tekstu faktury (PLN, USD, EUR)"""
    try:
        logger.info("💱 Wykrywam walutę z tekstu...")
        
        currency_patterns = {
            'USD': [r'\$', r'USD', r'US\s*DOLLAR', r'DOLAR'],
            'EUR': [r'€', r'EUR', r'EURO']
        }
        
        text_upper = text.upper()
        
        # Sprawdź wzorce walut
        for currency, patterns in currency_patterns.items():
            for pattern in patterns:
                matches = re.findall(pattern, text_upper)
                if len(matches) >= 2:  # Minimum 2 wystąpienia dla pewności
                    logger.info(f"💱 Wykryto walutę: {currency} ({len(matches)} wystąpień)")
                    return currency
        
        # Sprawdź pojedyncze wystąpienia
        for currency, patterns in currency_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text_upper):
                    logger.info(f"💱 Prawdopodobna waluta: {currency}")
                    return currency
        
        # Sprawdź wzorce kwot
        if re.search(r'\d+[.,]\d{2}\s*\$', text):
            logger.info("💱 Wykryto USD po wzorcu kwoty")
            return 'USD'
        elif re.search(r'\d+[.,]\d{2}\s*€', text):
            logger.info("💱 Wykryto EUR po wzorcu kwoty")
            return 'EUR'
        
        # Domyślnie PLN
        logger.info("💱 Nie wykryto waluty obcej - domyślnie PLN")
        return 'PLN'
        
    except Exception as e:
        logger.error(f"❌ Błąd wykrywania waluty: {str(e)}")
        return 'PLN'

def load_currency_cache():
    """Ładuje cache kursów walut"""
    try:
        if os.path.exists(CURRENCY_CACHE_FILE):
            with open(CURRENCY_CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    except Exception as e:
        logger.error(f"❌ Błąd ładowania cache walut: {str(e)}")
        return {}

def save_currency_cache(cache):
    """Zapisuje cache kursów walut"""
    try:
        with open(CURRENCY_CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        logger.error(f"❌ Błąd zapisu cache walut: {str(e)}")
        return False

def get_exchange_rate(currency, date_str=None):
    """🆕 v1.05 - Pobiera kurs waluty z NBP API z cache"""
    try:
        if currency == 'PLN':
            return 1.0
            
        if currency not in SUPPORTED_CURRENCIES:
            logger.warning(f"⚠️ Nieobsługiwana waluta: {currency}")
            return None
        
        # Przygotuj datę
        if date_str:
            try:
                date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                date_param = date_obj.strftime('%Y-%m-%d')
            except:
                date_param = datetime.now().strftime('%Y-%m-%d')
        else:
            date_param = datetime.now().strftime('%Y-%m-%d')
        
        # Sprawdź cache
        cache = load_currency_cache()
        cache_key = f"{currency}_{date_param}"
        
        if cache_key in cache:
            # Sprawdź czy cache nie jest starszy niż 24h
            cache_time = datetime.fromisoformat(cache[cache_key]['timestamp'])
            if datetime.now() - cache_time < timedelta(hours=24):
                rate = cache[cache_key]['rate']
                logger.info(f"💱 Kurs {currency} z cache: {rate} PLN")
                return rate
        
        # Pobierz z NBP API
        logger.info(f"💱 Pobieram kurs {currency} z NBP API...")
        
        url = f"{NBP_API_URL}/{currency}/{date_param}/"
        
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            rate = data['rates'][0]['mid']
            
            # Zapisz do cache
            cache[cache_key] = {
                'rate': rate,
                'timestamp': datetime.now().isoformat(),
                'date': date_param
            }
            save_currency_cache(cache)
            
            logger.info(f"💱 Kurs {currency}: {rate} PLN (data: {date_param})")
            return rate
            
        else:
            # Fallback - najnowszy dostępny kurs
            logger.warning(f"⚠️ Brak kursu na {date_param}, próbuję najnowszy...")
            url_latest = f"{NBP_API_URL}/{currency}/"
            response = requests.get(url_latest, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                rate = data['rates'][0]['mid']
                effective_date = data['rates'][0]['effectiveDate']
                
                # Zapisz do cache
                cache_key_latest = f"{currency}_{effective_date}"
                cache[cache_key_latest] = {
                    'rate': rate,
                    'timestamp': datetime.now().isoformat(),
                    'date': effective_date
                }
                save_currency_cache(cache)
                
                logger.info(f"💱 Kurs {currency} (najnowszy {effective_date}): {rate} PLN")
                return rate
            
        logger.error(f"❌ Nie udało się pobrać kursu {currency}")
        return None
        
    except Exception as e:
        logger.error(f"❌ Błąd pobierania kursu {currency}: {str(e)}")
        return None

def convert_to_pln(amount, currency, exchange_rate=None):
    """🆕 v1.05 - Konwertuje kwotę na PLN"""
    try:
        if currency == 'PLN':
            return amount
            
        if not exchange_rate:
            exchange_rate = get_exchange_rate(currency)
            
        if exchange_rate:
            pln_amount = amount * exchange_rate
            logger.info(f"💱 {amount} {currency} = {pln_amount:.2f} PLN (kurs: {exchange_rate})")
            return round(pln_amount, 2)
        
        logger.warning(f"⚠️ Nie udało się skonwertować {amount} {currency} - zwracam oryginalną kwotę")
        return amount  # Fallback
        
    except Exception as e:
        logger.error(f"❌ Błąd konwersji: {str(e)}")
        return amount

def format_currency_info(amount, currency, rate=None):
    """Formatuje informację o walucie dla opisu"""
    try:
        if currency == 'PLN':
            return ""
        
        if rate:
            return f" ({amount} {currency}, kurs: {rate})"
        else:
            return f" ({amount} {currency})"
            
    except Exception as e:
        return f" ({currency})"

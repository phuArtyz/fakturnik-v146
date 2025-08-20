#!/usr/bin/env python3
"""
Universal Parser v1.3 - Z analizą struktury wizualnej
Obsługuje wszystkie typy dokumentów + pamięć parsera + analiza sekcji
Data: 17.07.2025
"""

import re
import logging
import json
import os
import hashlib
import time
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from functools import lru_cache, wraps

logger = logging.getLogger(__name__)

# Cache statistics
CACHE_STATS = {
    'hits': 0,
    'misses': 0,
    'total_time_saved': 0.0
}

# Ścieżki do plików pamięci parsera z fallback
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_DIR = os.path.join(BASE_DIR, 'cache')

# Podstawowe ścieżki 
PARSER_MEMORY_FILE = '/opt/faktury-app/parser_memory.json'
PARSER_LEARNING_FILE = '/opt/faktury-app/parser_learning.json'

# Fallback ścieżki (lokalne kopie)
LOCAL_PARSER_MEMORY_FILE = os.path.join(BASE_DIR, 'parser_memory.json')
LOCAL_PARSER_LEARNING_FILE = os.path.join(BASE_DIR, 'parser_learning.json')
CACHE_PARSER_MEMORY_FILE = os.path.join(CACHE_DIR, 'parser_memory.json')
CACHE_PARSER_LEARNING_FILE = os.path.join(CACHE_DIR, 'parser_learning.json')

# Upewnij się że katalog cache istnieje
def ensure_cache_directory():
    """Tworzy katalog cache jeśli nie istnieje"""
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        logger.info(f"📁 Cache directory ensured: {CACHE_DIR}")
        return True
    except Exception as e:
        logger.warning(f"⚠️ Cannot create cache directory: {e}")
        return False

def load_parser_memory():
    """Wczytaj pamięć parsera z fallback system"""
    default_memory = {"kontrahenci": {}, "wzorce_sukcesu": {}}
    
    # Lista ścieżek do sprawdzenia (w kolejności priorytetu)
    paths_to_check = [
        PARSER_MEMORY_FILE,
        LOCAL_PARSER_MEMORY_FILE,
        CACHE_PARSER_MEMORY_FILE
    ]
    
    for file_path in paths_to_check:
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    memory = json.load(f)
                    logger.info(f"✅ Loaded parser memory from: {file_path}")
                    return memory
            except Exception as e:
                logger.warning(f"⚠️ Failed to load memory from {file_path}: {e}")
                continue
    
    logger.info("📝 No valid parser memory found, using defaults")
    return default_memory

def save_parser_memory(memory):
    """Zapisz pamięć parsera z fallback system"""
    ensure_cache_directory()
    
    # Lista ścieżek do zapisania (próbuj wszystkie)
    paths_to_save = [
        PARSER_MEMORY_FILE,
        LOCAL_PARSER_MEMORY_FILE,
        CACHE_PARSER_MEMORY_FILE
    ]
    
    saved_count = 0
    for file_path in paths_to_save:
        try:
            # Upewnij się że katalog istnieje
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(memory, f, ensure_ascii=False, indent=2)
            
            logger.info(f"✅ Saved parser memory to: {file_path}")
            saved_count += 1
        except Exception as e:
            logger.warning(f"⚠️ Failed to save memory to {file_path}: {e}")
    
    if saved_count == 0:
        logger.error("❌ Could not save parser memory to any location!")
    else:
        logger.info(f"💾 Parser memory saved to {saved_count} locations")

# ========== NOWE FUNKCJE V1.4 - MACHINE LEARNING LITE ==========

def load_parser_learning():
    """Wczytaj dane uczenia parsera z fallback system"""
    default_learning = {
        "version": "1.4",
        "learned_patterns": {},
        "field_corrections": {},
        "total_corrections": 0,
        "accuracy_stats": {}
    }
    
    # Lista ścieżek do sprawdzenia (w kolejności priorytetu)
    paths_to_check = [
        PARSER_LEARNING_FILE,
        LOCAL_PARSER_LEARNING_FILE,
        CACHE_PARSER_LEARNING_FILE
    ]
    
    for file_path in paths_to_check:
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    learning = json.load(f)
                    logger.info(f"✅ Loaded parser learning from: {file_path}")
                    return learning
            except Exception as e:
                logger.warning(f"⚠️ Failed to load learning from {file_path}: {e}")
                continue
    
    logger.info("📚 No valid parser learning found, using defaults")
    return default_learning

def save_parser_learning(learning_data):
    """Zapisz dane uczenia parsera z fallback system"""
    ensure_cache_directory()
    
    # Lista ścieżek do zapisania (próbuj wszystkie)
    paths_to_save = [
        PARSER_LEARNING_FILE,
        LOCAL_PARSER_LEARNING_FILE,
        CACHE_PARSER_LEARNING_FILE
    ]
    
    saved_count = 0
    for file_path in paths_to_save:
        try:
            # Upewnij się że katalog istnieje
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(learning_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"✅ Saved parser learning to: {file_path}")
            saved_count += 1
        except Exception as e:
            logger.warning(f"⚠️ Failed to save learning to {file_path}: {e}")
    
    if saved_count == 0:
        logger.error("❌ Could not save parser learning to any location!")
    else:
        logger.info(f"💾 Parser learning saved to {saved_count} locations")

def learn_from_correction(original_data: Dict, corrected_data: Dict, document_text: str, filename: str = None):
    """
    Uczy się z poprawek użytkownika.
    Porównuje original vs corrected i znajduje wzorce.
    
    Args:
        original_data: Dane rozpoznane przez parser
        corrected_data: Dane poprawione przez użytkownika
        document_text: Pełny tekst dokumentu
        filename: Nazwa pliku (opcjonalna)
    """
    learning = load_parser_learning()
    
    # Znajdź różnice
    corrections = {}
    for field, original_value in original_data.items():
        if field in corrected_data and original_value != corrected_data[field]:
            corrections[field] = {
                'original': original_value,
                'corrected': corrected_data[field]
            }
    
    if not corrections:
        logger.info("🎯 Brak poprawek - parser działał idealnie!")
        return
    
    logger.info(f"📚 Uczę się z {len(corrections)} poprawek")
    
    # Analizuj każdą poprawkę
    for field, correction in corrections.items():
        pattern_info = analyze_correction_pattern(
            document_text, 
            correction['original'], 
            correction['corrected'],
            field
        )
        
        # Zapisz wzorzec dla kontrahenta
        kontrahent = corrected_data.get('kontrahent', 'Unknown')
        if kontrahent not in learning['learned_patterns']:
            learning['learned_patterns'][kontrahent] = {
                'corrections': [],
                'rules': {},
                'success_count': 0
            }
        
        # Dodaj poprawkę
        learning['learned_patterns'][kontrahent]['corrections'].append({
            'date': datetime.now().isoformat(),
            'field': field,
            'original': correction['original'],
            'corrected': correction['corrected'],
            'pattern_found': pattern_info.get('pattern', ''),
            'location_hint': pattern_info.get('location', '')
        })
        
        # Ogranicz historię do 10 ostatnich
        learning['learned_patterns'][kontrahent]['corrections'] = \
            learning['learned_patterns'][kontrahent]['corrections'][-10:]
        
        # Zaktualizuj reguły
        if pattern_info.get('pattern'):
            learning['learned_patterns'][kontrahent]['rules'][field] = pattern_info
        
        # Aktualizuj statystyki pola
        if field not in learning['field_corrections']:
            learning['field_corrections'][field] = {
                'wrong_patterns': [],
                'correct_patterns': [],
                'success_rate': 0.0,
                'total_attempts': 0,
                'successful_attempts': 0
            }
        
        field_stats = learning['field_corrections'][field]
        field_stats['total_attempts'] += 1
        
        # Zapisz niedziałający wzorzec
        if pattern_info.get('failed_pattern'):
            if pattern_info['failed_pattern'] not in field_stats['wrong_patterns']:
                field_stats['wrong_patterns'].append(pattern_info['failed_pattern'])
        
        # Zapisz działający wzorzec
        if pattern_info.get('pattern'):
            if pattern_info['pattern'] not in field_stats['correct_patterns']:
                field_stats['correct_patterns'].append(pattern_info['pattern'])
    
    # Zaktualizuj licznik
    learning['total_corrections'] += len(corrections)
    
    # Zapisz
    save_parser_learning(learning)
    logger.info(f"💾 Zapisano wiedzę z {len(corrections)} poprawek")

def analyze_correction_pattern(text: str, wrong_value: any, correct_value: any, field_name: str) -> Dict:
    """
    Analizuje jak znaleźć poprawną wartość w dokumencie.
    
    Returns:
        {
            'pattern': 'regex który znajdzie correct_value',
            'location': 'wskazówka gdzie szukać',
            'confidence': 0.9,
            'failed_pattern': 'pattern który dał wrong_value'
        }
    """
    result = {
        'pattern': None,
        'location': None,
        'confidence': 0.0,
        'failed_pattern': None
    }
    
    # Konwertuj na string dla analizy
    correct_str = str(correct_value).strip()
    wrong_str = str(wrong_value).strip() if wrong_value else ''
    
    # Znajdź gdzie w dokumencie jest poprawna wartość
    if correct_str and correct_str in text:
        pos = text.find(correct_str)
        # Kontekst: 50 znaków przed i 20 po
        context_start = max(0, pos - 50)
        context_end = min(len(text), pos + len(correct_str) + 20)
        context = text[context_start:context_end]
        
        # Analizuj kontekst dla różnych pól
        if field_name == 'kontrahent':
            # Szukaj wskazówek gdzie jest kontrahent
            if 'SPRZEDAWCA:' in context.upper():
                result['pattern'] = r'SPRZEDAWCA:\s*\n\s*([^\n]+?)(?=\n)'
                result['location'] = 'po_etykiecie_sprzedawca'
                result['confidence'] = 0.95
            elif pos < len(text) * 0.3:
                result['location'] = 'header_dokumentu'
                result['confidence'] = 0.8
            
        elif field_name in ['kwota_netto', 'vat', 'brutto']:
            # Analizuj wzorzec kwoty
            if 'RAZEM' in context.upper():
                result['location'] = 'sekcja_razem'
                result['confidence'] = 0.9
            elif 'SUMA' in context.upper():
                result['location'] = 'sekcja_suma'
                result['confidence'] = 0.85
            
            # Stwórz pattern dla tej kwoty
            # Escape special chars in amount
            amount_escaped = re.escape(correct_str)
            result['pattern'] = f'({amount_escaped})'
            
        elif field_name == 'nip':
            if 'NIP' in context.upper():
                result['pattern'] = r'NIP[:\s]*([0-9\s\-]+)'
                result['location'] = 'po_slowie_nip'
                result['confidence'] = 0.95
            
        elif field_name == 'termin_platnosci':
            if 'TERMIN' in context.upper():
                result['pattern'] = r'termin[^:]*:[\s]*([0-9\.\-/]+|\d+\s*dni)'
                result['location'] = 'po_slowie_termin'
                result['confidence'] = 0.9
    
    # Analizuj dlaczego parser wziął złą wartość
    if wrong_str:
        # Tu można dodać analizę błędnych wzorców
        result['failed_pattern'] = f'value_was:{wrong_str}'
    
    return result

def apply_learned_knowledge(text: str, parsed_data: Dict) -> Tuple[Dict, Dict[str, float]]:
    """
    Stosuje nauczoną wiedzę do poprawy wyników parsowania.
    
    Args:
        text: Tekst dokumentu
        parsed_data: Dane z parsera
        
    Returns:
        (poprawione_dane, confidence_updates)
    """
    learning = load_parser_learning()
    
    # Kopia danych do modyfikacji
    improved_data = parsed_data.copy()
    confidence_updates = {}
    
    # Sprawdź czy znamy tego kontrahenta
    kontrahent = parsed_data.get('kontrahent', '')
    
    if kontrahent in learning['learned_patterns']:
        logger.info(f"🎓 Znaleziono wiedzę dla kontrahenta: {kontrahent}")
        
        rules = learning['learned_patterns'][kontrahent].get('rules', {})
        corrections_count = len(learning['learned_patterns'][kontrahent].get('corrections', []))
        
        # Aplikuj reguły dla każdego pola
        for field, rule_info in rules.items():
            if rule_info.get('pattern'):
                try:
                    # Spróbuj użyć nauczonego patternu
                    match = re.search(rule_info['pattern'], text, re.IGNORECASE)
                    if match:
                        new_value = match.group(1).strip()
                        
                        # Jeśli znaleźliśmy inną wartość niż parser
                        if new_value and str(new_value) != str(parsed_data.get(field, '')):
                            improved_data[field] = new_value
                            # Wysoka pewność jeśli mamy dużo poprawek
                            confidence_updates[field] = min(0.95, 0.7 + (corrections_count * 0.05))
                            logger.info(f"✅ Zastosowano nauczoną regułę dla {field}: {new_value}")
                except Exception as e:
                    logger.warning(f"Błąd aplikowania reguły dla {field}: {e}")
    
    # Sprawdź ogólne wzorce dla pól
    field_corrections = learning.get('field_corrections', {})
    
    for field, stats in field_corrections.items():
        if field in parsed_data and stats.get('correct_patterns'):
            # Użyj najczęściej działającego patternu
            for pattern in stats['correct_patterns'][-3:]:  # Ostatnie 3 wzorce
                try:
                    match = re.search(pattern, text, re.IGNORECASE)
                    if match:
                        new_value = match.group(1).strip()
                        if new_value and str(new_value) != str(parsed_data.get(field, '')):
                            if field not in improved_data or not improved_data[field]:
                                improved_data[field] = new_value
                                # Pewność zależy od success rate
                                confidence_updates[field] = stats.get('success_rate', 0.5)
                                logger.info(f"📈 Użyto ogólnego wzorca dla {field}: {new_value}")
                            break
                except:
                    continue
    
    return improved_data, confidence_updates

def update_extraction_confidence(field: str, pattern: str, success: bool):
    """
    Aktualizuje pewność dla metod ekstrakcji.
    """
    learning = load_parser_learning()
    
    if field not in learning['field_corrections']:
        learning['field_corrections'][field] = {
            'wrong_patterns': [],
            'correct_patterns': [],
            'success_rate': 0.0,
            'total_attempts': 0,
            'successful_attempts': 0
        }
    
    stats = learning['field_corrections'][field]
    stats['total_attempts'] += 1
    
    if success:
        stats['successful_attempts'] += 1
        if pattern and pattern not in stats['correct_patterns']:
            stats['correct_patterns'].append(pattern)
        # Usuń z błędnych jeśli tam był
        if pattern in stats['wrong_patterns']:
            stats['wrong_patterns'].remove(pattern)
    else:
        if pattern and pattern not in stats['wrong_patterns']:
            stats['wrong_patterns'].append(pattern)
    
    # Oblicz success rate
    if stats['total_attempts'] > 0:
        stats['success_rate'] = stats['successful_attempts'] / stats['total_attempts']
    
    save_parser_learning(learning)
    
    logger.info(f"📊 Zaktualizowano pewność dla {field}: {stats['success_rate']:.2%}")

def get_learning_stats() -> Dict:
    """
    Zwraca statystyki uczenia parsera.
    """
    learning = load_parser_learning()
    
    total_suppliers = len(learning.get('learned_patterns', {}))
    total_corrections = learning.get('total_corrections', 0)
    
    # Oblicz średnią skuteczność
    field_stats = learning.get('field_corrections', {})
    avg_success_rate = 0.0
    if field_stats:
        rates = [stats.get('success_rate', 0) for stats in field_stats.values()]
        if rates:
            avg_success_rate = sum(rates) / len(rates)
    
    return {
        'total_suppliers_learned': total_suppliers,
        'total_corrections': total_corrections,
        'average_success_rate': round(avg_success_rate * 100, 1),
        'problematic_fields': [field for field, stats in field_stats.items() 
                              if stats.get('success_rate', 0) < 0.5],
        'best_fields': [field for field, stats in field_stats.items() 
                       if stats.get('success_rate', 0) > 0.8]
    }

def update_contractor_memory(kontrahent, invoice_data, user_selections):
    """Aktualizuj pamięć kontrahenta o wybory użytkownika"""
    if not kontrahent:
        return
        
    memory = load_parser_memory()
    
    if kontrahent not in memory['kontrahenci']:
        memory['kontrahenci'][kontrahent] = {
            'pierwsza_wizyta': datetime.now().isoformat()
        }
    
    # Zapisz domyślne wartości z wyborów użytkownika
    contractor_data = memory['kontrahenci'][kontrahent]
    contractor_data.update({
        'domyslna_kategoria': user_selections.get('kategoria'),
        'domyslny_lokal': user_selections.get('lokal'),
        'domyslny_typ_dokumentu': invoice_data.get('typ', 'Faktura'),
        'domyslny_typ_kosztu': user_selections.get('typ_kosztu', 'Stały'),
        'nip': invoice_data.get('nip', ''),
        'ostatnia_aktualizacja': datetime.now().isoformat()
    })
    
    # Dodaj do historii
    if 'historia' not in contractor_data:
        contractor_data['historia'] = []
    
    contractor_data['historia'].append({
        'data': datetime.now().isoformat(),
        'kategoria': user_selections.get('kategoria'),
        'lokal': user_selections.get('lokal'),
        'kwota': invoice_data.get('brutto', 0),
        'numer': invoice_data.get('numer', '')
    })
    
    # Ogranicz historię do ostatnich 10 wpisów
    contractor_data['historia'] = contractor_data['historia'][-10:]
    
    save_parser_memory(memory)
    logger.info(f"💾 Zaktualizowano pamięć kontrahenta: {kontrahent}")

def get_contractor_defaults(kontrahent):
    """Pobierz domyślne wartości dla kontrahenta"""
    if not kontrahent:
        return {}
        
    memory = load_parser_memory()
    
    if kontrahent in memory['kontrahenci']:
        contractor_data = memory['kontrahenci'][kontrahent]
        return {
            'kategoria': contractor_data.get('domyslna_kategoria'),
            'lokal': contractor_data.get('domyslny_lokal'),
            'typ_dokumentu': contractor_data.get('domyslny_typ_dokumentu'),
            'typ_kosztu': contractor_data.get('domyslny_typ_kosztu'),
            'suggested': True,
            'historia_count': len(contractor_data.get('historia', []))
        }
    
    return {'suggested': False}

# Nasze NIP-y (NIGDY jako sprzedawca)
OUR_NIPS = ["9552406035", "955-240-60-35", "955 240 60 35"]

def extract_all_numbers(text: str) -> Dict[str, List]:
    """
    Znajduje WSZYSTKIE liczby w dokumencie i klasyfikuje je
    
    Returns:
        {
            'amounts': [(value, position, raw_text), ...],
            'dates': [(date, position, raw_text), ...],
            'nips': [(nip, position, raw_text), ...],
            'other': [(number, position, raw_text), ...]
        }
    """
    results = {
        'amounts': [],
        'dates': [],
        'nips': [],
        'other': []
    }
    
    # 1. KWOTY - wszystkie możliwe formaty
    amount_patterns = [
        # Format: "15 778.84" lub "15 778,84" (spacje jako separatory)
        (r'(\d{1,3}(?:\s\d{3})*[.,]\d{2})', 'space_separator'),
        # Format: "1.910,00" (kropka jako separator tysięcy)
        (r'(\d{1,3}(?:\.\d{3})*,\d{2})', 'dot_separator'),
        # Format: "1,910.00" (przecinek jako separator tysięcy)
        (r'(\d{1,3}(?:,\d{3})*\.\d{2})', 'comma_separator'),
        # Format: "1910,00" lub "1910.00" (bez separatorów)
        (r'(\d{4,}[.,]\d{2})', 'no_separator'),
        # Format: "1800" (bez groszy, min 3 cyfry)
        (r'(?<!\d)(\d{3,6})(?!\d)', 'no_decimal'),
    ]
    
    for pattern, format_type in amount_patterns:
        for match in re.finditer(pattern, text):
            raw_text = match.group(1)
            position = match.start()
            
            # Konwertuj do float
            value = parse_amount(raw_text)
            
            # Sprawdź kontekst - czy to kwota?
            context = text[max(0, position-30):position+len(raw_text)+30]
            if is_amount_context(context):
                results['amounts'].append((value, position, raw_text))
    
    # 2. DATY - różne formaty
    date_patterns = [
        r'(\d{2}[.\-/]\d{2}[.\-/]\d{4})',  # DD.MM.YYYY
        r'(\d{4}[.\-/]\d{2}[.\-/]\d{2})',  # YYYY-MM-DD
        r'(\d{1,2}\s+\w+\s+\d{4})',        # 1 lipca 2025
    ]
    
    for pattern in date_patterns:
        for match in re.finditer(pattern, text):
            raw_text = match.group(1)
            position = match.start()
            results['dates'].append((raw_text, position, raw_text))
    
    # 3. NIP-y
    nip_patterns = [
        r'(\d{3}[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2})',  # XXX-XXX-XX-XX
        r'(\d{3}[\s\-]?\d{2}[\s\-]?\d{2}[\s\-]?\d{3})',  # XXX-XX-XX-XXX
        r'(\d{10})',                                       # XXXXXXXXXX
    ]
    
    for pattern in nip_patterns:
        for match in re.finditer(pattern, text):
            raw_text = match.group(1)
            position = match.start()
            # Sprawdź kontekst NIP
            context = text[max(0, position-20):position+len(raw_text)+5]
            if 'NIP' in context.upper() or 'VAT' in context.upper():
                nip_clean = raw_text.replace('-', '').replace(' ', '')
                results['nips'].append((nip_clean, position, raw_text))
    
    return results

def detect_correction_universal(text: str) -> tuple:
    """🔧 Wykrywa czy dokument to faktura korygująca + wyciąga numer oryginalnej faktury"""
    
    # Wzorce do wyciągnięcia numeru oryginalnej faktury
    original_invoice_patterns = [
        r'korekta\s+(?:do\s+)?faktury?\s+nr[\.:\s]*([A-Z0-9\-/]+)',
        r'korekta\s+faktury?\s+([A-Z0-9\-/]+)',
        r'(?:do|dla)\s+faktury?\s+nr[\.:\s]*([A-Z0-9\-/]+)',
        r'faktura\s+koryguje\s+nr[\.:\s]*([A-Z0-9\-/]+)',
        r'odnosi\s+się\s+do\s+faktury?\s+([A-Z0-9\-/]+)',
        r'korekta\s+nr[\.:\s]*\d+[\/\-]\d+\s+do\s+faktury?\s+([A-Z0-9\-/]+)',
        r'oryginalna\s+faktura\s+nr[\.:\s]*([A-Z0-9\-/]+)'
    ]
    
    correction_keywords = [
        'korekta faktury', 'faktura korygująca', 'nota korekty',
        'korekta do faktury', 'faktura korekta', 'dokument korygujący',
        'korekta nr', 'correction invoice', 'nota korygująca',
        'storowano', 'anulowano', 'zwrot', 'refund'
    ]
    
    text_lower = text.lower()
    original_invoice_number = None
    is_correction = False
    
    # 1. Najpierw sprawdź czy można wyciągnąć numer oryginalnej faktury
    for pattern in original_invoice_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            original_invoice_number = match.group(1).strip()
            is_correction = True
            logger.info(f"🔧 Wykryto korektę do faktury: {original_invoice_number}")
            break
    
    # 2. Jeśli nie znaleziono numeru, sprawdź ogólne wzorce korekty
    if not is_correction:
        for keyword in correction_keywords:
            if keyword in text_lower:
                logger.info(f"🔧 Universal Parser: wykryto wzorzec korekty '{keyword}'")
                is_correction = True
                break
    
    # 3. Sprawdź nagłówek dokumentu (pierwsze 300 znaków)
    if not is_correction:
        header = text_lower[:300]
        if ('korekta' in header or 'koryguj' in header):
            logger.info("🔧 Universal Parser: wykryto 'korekta' w nagłówku")
            is_correction = True
    
    # 4. Sprawdź czy są ujemne kwoty w kluczowych miejscach
    if not is_correction:
        amount_sections = re.findall(r'(razem|suma|brutto|total|do zapłaty)[\s:]*[-−(]\s*\d+', text_lower)
        if amount_sections:
            logger.info(f"🔧 Universal Parser: wykryto ujemne kwoty finalne - prawdopodobna korekta")
            is_correction = True
    
    return is_correction, original_invoice_number

def parse_amount(text: str) -> float:
    """Konwertuje różne formaty kwot na float - obsługuje też kwoty ujemne"""
    original_text = text
    
    # ➖ OBSŁUGA KWOT UJEMNYCH
    is_negative = False
    if (text.startswith('-') or text.startswith('−') or 
        (text.startswith('(') and text.endswith(')')) or
        text.lower().startswith('minus')):
        is_negative = True
        text = text.replace('-', '').replace('−', '').replace('(', '').replace(')', '')
        text = re.sub(r'^minus\s*', '', text, flags=re.IGNORECASE)
    
    # Usuń wszystkie spacje
    text = text.replace(' ', '')
    
    # Obsługa różnych formatów
    if ',' in text and '.' in text:
        # Który separator jest dalej? To separator dziesiętny
        if text.rindex(',') > text.rindex('.'):
            # Format: 1.234,56
            text = text.replace('.', '').replace(',', '.')
        else:
            # Format: 1,234.56
            text = text.replace(',', '')
    elif ',' in text:
        # Format: 1234,56
        text = text.replace(',', '.')
    
    try:
        result = float(text)
        if is_negative:
            result = -result
            logger.info(f"➖ Universal Parser: negative amount {original_text} → {result}")
        return result
    except:
        return 0.0

def is_amount_context(context: str) -> bool:
    """Sprawdza czy kontekst wskazuje na kwotę"""
    amount_keywords = [
        'netto', 'vat', 'brutto', 'razem', 'suma', 'kwota', 'wartość',
        'cena', 'opłat', 'należn', 'zapłat', 'pln', 'zł', 'euro', 'usd',
        'total', 'amount', 'price', 'cost', 'value'
    ]
    
    context_lower = context.lower()
    return any(keyword in context_lower for keyword in amount_keywords)

def find_amounts_in_line(text: str) -> List[float]:
    """Znajduje wszystkie kwoty w jednej linii tekstu"""
    amounts = []
    
    # Pattern dla kwot w linii
    patterns = [
        r'(\d{1,3}(?:\s\d{3})*[.,]\d{2})',  # Ze spacjami
        r'(\d{1,}[.,]\d{2})',                # Bez spacji
        r'(\d{3,})',                         # Bez groszy (min 3 cyfry)
    ]
    
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            amount = parse_amount(match.group(1))
            if 0.01 <= amount <= 999999.99:  # Rozsądny zakres
                amounts.append(amount)
    
    return amounts

def classify_three_amounts(amounts: List[float]) -> Dict[str, float]:
    """
    Klasyfikuje 3 kwoty jako netto, VAT, brutto
    Zasada: brutto = największa, VAT = najmniejsza, netto = środkowa
    """
    if len(amounts) != 3:
        return {}
    
    sorted_amounts = sorted(amounts)
    
    # Weryfikacja: brutto ≈ netto + vat
    vat = sorted_amounts[0]
    netto = sorted_amounts[1]
    brutto = sorted_amounts[2]
    
    expected_brutto = netto + vat
    if abs(brutto - expected_brutto) < 0.05:  # 5 groszy tolerancji
        return {
            'netto': netto,
            'vat': vat,
            'brutto': brutto
        }
    
    return {}

def identify_role_by_nip(nips: List[str]) -> Dict[str, str]:
    """
    Określa role na podstawie NIP
    Jeśli znajdzie nasz NIP - my jesteśmy nabywcą
    """
    our_nips_normalized = [nip.replace('-', '').replace(' ', '') for nip in OUR_NIPS]
    
    roles = {
        'our_role': None,
        'supplier_nip': None,
        'our_nip': None
    }
    
    for nip in nips:
        nip_clean = nip.replace('-', '').replace(' ', '')
        if nip_clean in our_nips_normalized:
            roles['our_role'] = 'buyer'
            roles['our_nip'] = nip_clean
        else:
            # To może być NIP sprzedawcy
            if not roles['supplier_nip']:
                roles['supplier_nip'] = nip_clean
    
    return roles

def contextualize_amounts(text: str, all_numbers: Dict) -> Dict[str, float]:
    """
    ULEPSZONA analiza kwot - obsługuje wszystkie typy faktur
    🔧 ENHANCED v1.46: Priorytet dla sekcji podsumowania
    """
    # 🔧 NOWE v1.46: Użyj ulepszonej funkcji extract_summary_amounts
    try:
        from services.enhanced_amount_extractor import extract_summary_amounts
        enhanced_result = extract_summary_amounts(text)
        
        # Jeśli uzyskano wysoką pewność, użyj tego wyniku
        if enhanced_result['confidence'] >= 0.75:
            logger.info(f"🎯 ENHANCED: Używam extract_summary_amounts (confidence: {enhanced_result['confidence']:.2f})")
            return {
                'netto': enhanced_result['kwota_netto'],
                'vat': enhanced_result['vat'], 
                'brutto': enhanced_result['brutto']
            }
    except ImportError:
        logger.warning("⚠️ Enhanced amount extractor not available, using legacy method")
    except Exception as e:
        logger.warning(f"⚠️ Enhanced amount extractor failed: {e}")
    
    # FALLBACK: Stara metoda
    amounts = all_numbers.get('amounts', [])
    if not amounts:
        return {'netto': 0.0, 'vat': 0.0, 'brutto': 0.0}
    
    result = {
        'netto': 0.0,
        'vat': 0.0,
        'brutto': 0.0
    }
    
    # SPRAWDŹ CZY TO RACHUNEK BEZ VAT (Katarzyna)
    text_lower = text.lower()
    is_no_vat = detect_no_vat_invoice(text)
    
    # STRATEGIA 1: Szukaj tabel z "W tym:" (ZENTAX)
    table_pattern = r'w tym[:\s]*23%[:\s]*([0-9\s.,]+)\s+([0-9\s.,]+)\s+([0-9\s.,]+)'
    match = re.search(table_pattern, text, re.IGNORECASE)
    if match:
        netto = parse_amount(match.group(1))
        vat = parse_amount(match.group(2))
        brutto = parse_amount(match.group(3))
        if netto and vat and brutto:
            return {'netto': netto, 'vat': vat, 'brutto': brutto}
    
    # STRATEGIA 2: Szukaj 3 kwot obok siebie (Wspólnota)
    # Pattern dla "1 963,75  451,66   2 415,41"
    three_amounts_pattern = r'(\d{1,3}(?:\s\d{3})*,\d{2})\s+(\d{1,3}(?:\s\d{3})*,\d{2})\s+(\d{1,3}(?:\s\d{3})*,\d{2})'
    match = re.search(three_amounts_pattern, text)
    if match:
        amounts_found = []
        for i in range(1, 4):
            amount = parse_amount(match.group(i))
            if amount:
                amounts_found.append(amount)
        
        if len(amounts_found) == 3:
            classified = classify_three_amounts(amounts_found)
            if classified:
                return classified
    
    # STRATEGIA 3: Dla rachunków bez VAT - pojedyncza kwota
    if is_no_vat:
        single_amount = extract_single_amount(text)
        if single_amount > 0:
            return {
                'netto': single_amount,
                'vat': 0.0,
                'brutto': single_amount
            }
    
    # STRATEGIA 4: Szukaj linii z "RAZEM" lub podobnymi
    summary_patterns = [
        r'razem[:\s]*([^\n]+)',
        r'suma[:\s]*([^\n]+)',
        r'total[:\s]*([^\n]+)',
        r'łącznie[:\s]*([^\n]+)',
        r'do zapłaty[:\s]*([^\n]+)',
        r'kwota do zapłaty[:\s]*([^\n]+)'
    ]
    
    for pattern in summary_patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            line = match.group(1)
            line_amounts = find_amounts_in_line(line)
            
            # Jeśli znaleziono 3 kwoty w linii - klasyfikuj
            if len(line_amounts) == 3:
                classified = classify_three_amounts(line_amounts)
                if classified:
                    return classified
            # Jeśli 1 kwota - to prawdopodobnie brutto
            elif len(line_amounts) == 1:
                result['brutto'] = line_amounts[0]
                # Dla rachunku bez VAT, brutto = netto
                if is_no_vat:
                    result['netto'] = line_amounts[0]
                    result['vat'] = 0.0
                    return result
    
    # STRATEGIA 5: Szukaj kwot z etykietami
    labeled_patterns = [
        (r'netto[:\s]*([0-9\s.,]+)', 'netto'),
        (r'vat[:\s]*([0-9\s.,]+)', 'vat'),
        (r'brutto[:\s]*([0-9\s.,]+)', 'brutto'),
        (r'wartość\s+netto[:\s]*([0-9\s.,]+)', 'netto'),
        (r'podatek\s+vat[:\s]*([0-9\s.,]+)', 'vat'),
        (r'do\s+zapłaty[:\s]*([0-9\s.,]+)', 'brutto')
    ]
    
    for pattern, field in labeled_patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            amount_str = match.group(1)
            amount = parse_amount(amount_str)
            if amount > 0:
                result[field] = amount
    
    # STRATEGIA 6: Jeśli mamy brutto ale brak netto/vat
    if result['brutto'] > 0 and result['netto'] == 0:
        # Dla rachunku bez VAT
        if is_no_vat:
            result['netto'] = result['brutto']
            result['vat'] = 0.0
            return result
        
        # Próbuj znaleźć netto i vat które sumują się do brutto
        all_amounts = sorted([a[0] for a in amounts], reverse=True)
        if len(all_amounts) >= 3:
            for i in range(1, len(all_amounts)):
                for j in range(i+1, len(all_amounts)):
                    sum_check = all_amounts[i] + all_amounts[j]
                    if abs(sum_check - result['brutto']) < 0.05:
                        result['netto'] = max(all_amounts[i], all_amounts[j])
                        result['vat'] = min(all_amounts[i], all_amounts[j])
                        return result
    
    # STRATEGIA 7: Jeśli nie mamy brutto, użyj największej kwoty
    if result['brutto'] == 0 and amounts:
        sorted_amounts = sorted(amounts, key=lambda x: x[0], reverse=True)
        result['brutto'] = sorted_amounts[0][0]
        
        if is_no_vat:
            result['netto'] = result['brutto']
            result['vat'] = 0.0
    
    return result

def extract_entities_by_position(text: str, roles: Dict) -> Dict[str, str]:
    """
    ULEPSZONA ekstrakcja nazw firm
    """
    result = {
        'supplier_name': '',
        'buyer_name': ''
    }
    
    lines = text.split('\n')
    
    # STRATEGIA 1: Szukaj sekcji SPRZEDAWCA/NABYWCA
    seller_section_start = -1
    buyer_section_start = -1
    
    keywords_seller = ['SPRZEDAWCA', 'WYSTAWCA', 'DOSTAWCA', 'FIRMA', 'PRZEDSIĘBIORSTWO']
    keywords_buyer = ['NABYWCA', 'ODBIORCA', 'KUPUJĄCY', 'ZLECENIODAWCA']
    
    for i, line in enumerate(lines):
        line_upper = line.upper().strip()
        
        if any(kw in line_upper for kw in keywords_seller) and seller_section_start == -1:
            seller_section_start = i
        
        if any(kw in line_upper for kw in keywords_buyer) and buyer_section_start == -1:
            buyer_section_start = i
    
    # Wyciągnij nazwy z sekcji
    if seller_section_start >= 0:
        for i in range(seller_section_start + 1, min(seller_section_start + 10, len(lines))):
            line = lines[i].strip()
            if line and not re.match(r'^[-=_]+$', line):
                if not re.search(r'(ul\.|ulica|\d{2}-\d{3}|NIP|REGON|KRS)', line, re.IGNORECASE):
                    result['supplier_name'] = line
                    break
    
    if buyer_section_start >= 0:
        for i in range(buyer_section_start + 1, min(buyer_section_start + 10, len(lines))):
            line = lines[i].strip()
            if line and not re.match(r'^[-=_]+$', line):
                if not re.search(r'(ul\.|ulica|\d{2}-\d{3}|NIP|REGON|KRS)', line, re.IGNORECASE):
                    result['buyer_name'] = line
                    break
    
    # STRATEGIA 2: Jeśli nie znaleziono, szukaj pierwszej nazwy firmy
    if not result['supplier_name']:
        for i, line in enumerate(lines[:30]):  # Pierwsze 30 linii
            line = line.strip()
            # Szukaj linii z nazwą firmy (sp. z o.o., S.A., cudzysłowy, etc.)
            if (re.search(r'(sp\.?\s*z\s*o\.?\s*o|s\.?\s*a\.?|"[^"]+")', line, re.IGNORECASE) and
                not re.search(r'(nabywca|odbiorca|nip.*955)', line, re.IGNORECASE)):
                # Sprawdź czy następna linia to adres
                if i < len(lines)-1 and re.search(r'(ul\.|ulica|\d{2}-\d{3})', lines[i+1], re.IGNORECASE):
                    result['supplier_name'] = line
                    break
            # Lub jest nazwą osoby (dla Katarzyna)
            elif (len(line.split()) == 2 and 
                  all(word[0].isupper() for word in line.split()) and
                  i < len(lines)-1 and 'ul.' in lines[i+1].lower()):
                result['supplier_name'] = line
                break
    
    # Przypisz role
    if roles.get('our_role') == 'buyer':
        return {
            'kontrahent': result['supplier_name'],
            'our_name': result['buyer_name']
        }
    else:
        return {
            'kontrahent': result['supplier_name'],
            'our_name': result['buyer_name']
        }

def extract_supplier_intelligent(text: str, memory=None):
    """Inteligentnie znajdź kontrahenta - z pamięcią"""
    
    # 1. Sprawdź pamięć
    if memory and 'kontrahenci' in memory:
        for nazwa, info in memory['kontrahenci'].items():
            if nazwa.lower() in text.lower():
                logger.info(f"✅ Znaleziono w pamięci: {nazwa}")
                return nazwa
    
    # 2. Szukaj po "Sprzedawca:"
    sprzedawca_patterns = [
        # Nowy pattern - następna niepusta linia po Sprzedawca (dla Katarzyny)
        r'Sprzedawca:\s*\n\s*([A-ZĄĆĘŁŃÓŚŹŻ][A-Za-ząćęłńóśźż]+\s+[A-ZĄĆĘŁŃÓŚŹŻ][A-Za-ząćęłńóśźż]+)',
        r'Sprzedawca:\s*\n\s*([^\n]+?)(?:\n|$)',
        r'SPRZEDAWCA:\s*\n\s*([^\n]+?)(?:\n|$)'
    ]
    
    for pattern in sprzedawca_patterns:
        match = re.search(pattern, text)
        if match:
            kontrahent = match.group(1).strip()
            # Oczyść z niepotrzebnych znaków
            if kontrahent and len(kontrahent) > 3 and kontrahent.upper() != 'NABYWCA:':
                return kontrahent
    
    return None

def detect_no_vat_invoice(text: str) -> bool:
    """Wykryj rachunek bez VAT"""
    no_vat_keywords = [
        'zwolniony z podatku vat',
        'zwolniony podmiotowo z podatku vat',
        'zwolniona z vat',
        'nie jest płatnikiem vat',
        'nie jestem płatnikiem vat'
    ]
    
    text_lower = text.lower()
    for keyword in no_vat_keywords:
        if keyword in text_lower:
            return True
    return False

def extract_single_amount(text: str) -> float:
    """Wyciągnij pojedynczą kwotę dla rachunku bez VAT"""
    # Szukaj przy słowie RAZEM
    razem_patterns = [
        r'RAZEM\s+([0-9]+(?:[,.\s][0-9]+)*)\s*ZŁ',
        r'RAZEM\s+([0-9]+(?:[,.\s][0-9]+)*)',
        r'Razem:\s*([0-9]+(?:[,.\s][0-9]+)*)'
    ]
    
    for pattern in razem_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            amount = parse_amount(match.group(1))
            if amount > 0:
                return amount
    
    return 0

def parse_relative_payment_term(text: str, data_wystawienia: str) -> Optional[str]:
    """Parsuj termin płatności typu '3 dni'"""
    patterns = [
        r'TERMIN PŁATNOŚCI\s*[:]*\s*(\d+)\s*dni',
        r'Termin płatności\s*[:]*\s*(\d+)\s*dni',
        r'termin zaplaty\s*[:]*\s*(\d+)\s*dni',
        r'termin zapłaty\s*[:]*\s*(\d+)\s*dni'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            dni = int(match.group(1))
            if data_wystawienia:
                # Oblicz datę
                try:
                    # Parsuj różne formaty daty
                    for date_format in ['%Y-%m-%d', '%d.%m.%Y', '%d-%m-%Y']:
                        try:
                            data_obj = datetime.strptime(data_wystawienia, date_format)
                            termin = data_obj + timedelta(days=dni)
                            return termin.strftime('%Y-%m-%d')
                        except:
                            continue
                except:
                    pass
    
    return None

def extract_invoice_number(text: str) -> str:
    """Wyciągnij numer faktury/rachunku"""
    patterns = [
        r'RACHUNEK NR\s*([^\n]+)',
        r'Rachunek nr\s*([^\n]+)',
        r'FAKTURA NR\s*([^\n]+)',
        r'Faktura nr\s*([^\n]+)',
        r'INVOICE NO\.?\s*([^\n]+)'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    
    return ''

def extract_payment_date_universal(text: str, dates: List) -> Optional[str]:
    """
    Uniwersalne wykrywanie terminu płatności
    """
    # ULEPSZONE - szukaj też "X dni"
    payment_keywords = [
        'termin płatności', 'termin platnosci', 'termin zapłaty', 'termin zaplaty',
        'payment due', 'due date', 'płatne do', 'zapłata do'
    ]
    
    text_lower = text.lower()
    
    # Strategia 1: Szukaj dat w kontekście terminu
    for keyword in payment_keywords:
        if keyword in text_lower:
            pos = text_lower.find(keyword)
            context = text[pos:pos+100]
            
            # Szukaj daty
            date_pattern = r'(\d{2}[.\-/]\d{2}[.\-/]\d{4}|\d{4}[.\-/]\d{2}[.\-/]\d{2})'
            match = re.search(date_pattern, context)
            if match:
                return match.group(1)
    
    # Strategia 2: Szukaj "X dni" (jak Katarzyna "3 dni")
    days_pattern = r'termin[^:]*:\s*(\d+)\s*dni'
    match = re.search(days_pattern, text_lower)
    if match:
        # Zwróć info o dniach (parser może obliczyć datę)
        return f"{match.group(1)} dni"
    
    return None

# ========== NOWE FUNKCJE V1.3 - ANALIZA STRUKTURY WIZUALNEJ ==========

def analyze_document_structure(text: str) -> Dict[str, Dict]:
    """
    Analizuje strukturę wizualną dokumentu i dzieli go na sekcje.
    
    Returns:
        {
            'header': {'start': 0, 'end': 100, 'lines': [...], 'confidence': 0.9},
            'body': {'start': 100, 'end': 300, 'lines': [...], 'confidence': 0.8},
            'footer': {'start': 300, 'end': 400, 'lines': [...], 'confidence': 0.85}
        }
    """
    lines = text.split('\n')
    total_lines = len(lines)
    
    if total_lines < 10:
        # Za krótki dokument - traktuj jako jedną sekcję
        return {
            'header': {'start': 0, 'end': total_lines, 'lines': lines, 'confidence': 0.5},
            'body': {'start': 0, 'end': 0, 'lines': [], 'confidence': 0},
            'footer': {'start': 0, 'end': 0, 'lines': [], 'confidence': 0}
        }
    
    # Znajdź granice sekcji
    boundaries = find_section_boundaries(lines)
    
    # Podziel na sekcje
    sections = {
        'header': {
            'start': 0,
            'end': boundaries['header_end'],
            'lines': lines[0:boundaries['header_end']],
            'confidence': 0.9
        },
        'body': {
            'start': boundaries['header_end'],
            'end': boundaries['footer_start'],
            'lines': lines[boundaries['header_end']:boundaries['footer_start']],
            'confidence': 0.85
        },
        'footer': {
            'start': boundaries['footer_start'],
            'end': total_lines,
            'lines': lines[boundaries['footer_start']:],
            'confidence': 0.8
        }
    }
    
    # Dodaj tekst do każdej sekcji
    for section_name, section_data in sections.items():
        section_data['text'] = '\n'.join(section_data['lines'])
    
    return sections

def find_section_boundaries(lines: List[str]) -> Dict[str, int]:
    """
    Znajduje granice sekcji dokumentu na podstawie wzorców i słów kluczowych.
    """
    total_lines = len(lines)
    
    # Domyślne granice (30% header, 50% body, 20% footer)
    header_end = int(total_lines * 0.3)
    footer_start = int(total_lines * 0.8)
    
    # Szukaj wskazówek gdzie kończy się header
    header_end_keywords = [
        'nabywca', 'odbiorca', 'kupujący', 'zleceniodawca',
        'pozycje', 'lp.', 'l.p.', 'nazwa towaru', 'opis'
    ]
    
    for i, line in enumerate(lines[:int(total_lines * 0.5)]):
        line_lower = line.lower()
        if any(keyword in line_lower for keyword in header_end_keywords):
            header_end = i
            break
    
    # Szukaj wskazówek gdzie zaczyna się footer
    footer_start_keywords = [
        'razem', 'suma', 'łącznie', 'do zapłaty', 'podsumowanie',
        'termin płatności', 'forma płatności', 'podpis', 'pieczątka'
    ]
    
    for i, line in enumerate(lines[int(total_lines * 0.5):]):
        line_lower = line.lower()
        if any(keyword in line_lower for keyword in footer_start_keywords):
            footer_start = int(total_lines * 0.5) + i
            break
    
    # Upewnij się, że granice mają sens
    if header_end >= footer_start:
        header_end = int(total_lines * 0.3)
        footer_start = int(total_lines * 0.8)
    
    return {
        'header_end': header_end,
        'footer_start': footer_start
    }

def extract_from_section(text: str, section: str, pattern: str, flags=re.IGNORECASE) -> Optional[str]:
    """
    Wyciąga dane z konkretnej sekcji dokumentu.
    
    Args:
        text: Pełny tekst dokumentu
        section: Nazwa sekcji ('header', 'body', 'footer')
        pattern: Regex pattern do znalezienia
        flags: Flagi regex
    
    Returns:
        Znaleziony tekst lub None
    """
    # Analizuj strukturę
    structure = analyze_document_structure(text)
    
    # Pobierz tekst z wybranej sekcji
    section_data = structure.get(section, {})
    section_text = section_data.get('text', '')
    
    if not section_text:
        return None
    
    # Szukaj w sekcji
    match = re.search(pattern, section_text, flags)
    if match:
        return match.group(1) if len(match.groups()) > 0 else match.group(0)
    
    return None

def confidence_by_position(field: str, section: str, value: any) -> float:
    """
    Oblicza poziom pewności na podstawie pozycji danych w dokumencie.
    
    Args:
        field: Nazwa pola (np. 'supplier_name', 'invoice_number')
        section: Sekcja gdzie znaleziono ('header', 'body', 'footer')
        value: Znaleziona wartość
    
    Returns:
        Poziom pewności od 0.0 do 1.0
    """
    # Mapa oczekiwanych sekcji dla każdego pola
    expected_sections = {
        'supplier_name': {'header': 0.95, 'body': 0.6, 'footer': 0.3},
        'supplier_nip': {'header': 0.9, 'body': 0.5, 'footer': 0.2},
        'invoice_number': {'header': 0.95, 'body': 0.4, 'footer': 0.2},
        'invoice_date': {'header': 0.9, 'body': 0.5, 'footer': 0.3},
        'buyer_name': {'header': 0.4, 'body': 0.9, 'footer': 0.2},
        'buyer_nip': {'header': 0.3, 'body': 0.9, 'footer': 0.2},
        'amount_netto': {'header': 0.2, 'body': 0.7, 'footer': 0.95},
        'amount_vat': {'header': 0.2, 'body': 0.7, 'footer': 0.95},
        'amount_brutto': {'header': 0.2, 'body': 0.7, 'footer': 0.95},
        'payment_date': {'header': 0.3, 'body': 0.4, 'footer': 0.9},
        'payment_method': {'header': 0.3, 'body': 0.4, 'footer': 0.85}
    }
    
    # Pobierz bazową pewność dla kombinacji pole-sekcja
    base_confidence = expected_sections.get(field, {}).get(section, 0.5)
    
    # Modyfikatory pewności
    modifiers = 1.0
    
    # Jeśli wartość jest pusta, obniż pewność
    if not value:
        modifiers *= 0.1
    
    # Jeśli wartość wygląda sensownie, zwiększ pewność
    if isinstance(value, str) and len(value) > 3:
        modifiers *= 1.1
    
    # Oblicz finalną pewność
    final_confidence = min(base_confidence * modifiers, 1.0)
    
    return round(final_confidence, 2)

# ========== CACHE LAYER FUNCTIONS ==========

def performance_timer(func):
    """Decorator do mierzenia czasu wykonania funkcji"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        execution_time = end_time - start_time
        logger.info(f"⏱️ {func.__name__} executed in {execution_time:.3f}s")
        return result
    return wrapper

def generate_cache_key(text: str, google_ai_data: Dict = None) -> str:
    """
    Generuje unikalny klucz cache na podstawie tekstu i ustawień
    """
    # Hash tekstu dla oszczędności pamięci
    text_hash = hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]
    
    # Dodaj hash ustawień Google AI jeśli są
    ai_hash = ""
    if google_ai_data:
        ai_str = json.dumps(google_ai_data, sort_keys=True)
        ai_hash = hashlib.sha256(ai_str.encode('utf-8')).hexdigest()[:8]
    
    cache_key = f"{text_hash}_{ai_hash}"
    return cache_key

def get_cache_stats() -> Dict:
    """Zwraca statystyki cache"""
    total_requests = CACHE_STATS['hits'] + CACHE_STATS['misses']
    hit_rate = (CACHE_STATS['hits'] / total_requests * 100) if total_requests > 0 else 0
    
    return {
        'total_requests': total_requests,
        'cache_hits': CACHE_STATS['hits'],
        'cache_misses': CACHE_STATS['misses'],
        'hit_rate_percent': round(hit_rate, 2),
        'time_saved_seconds': round(CACHE_STATS['total_time_saved'], 3)
    }

def reset_cache_stats():
    """Resetuje statystyki cache"""
    CACHE_STATS['hits'] = 0
    CACHE_STATS['misses'] = 0
    CACHE_STATS['total_time_saved'] = 0.0
    logger.info("🔄 Cache statistics reset")

# Simple cache storage instead of lru_cache for complex objects
_DOCUMENT_CACHE = {}
_CACHE_MAX_SIZE = 1000

def _get_from_cache(text_hash: str, ai_hash: str, text: str, google_ai_data: Dict) -> Optional[Dict]:
    """Get result from cache if available"""
    cache_key = f"{text_hash}_{ai_hash}"
    if cache_key in _DOCUMENT_CACHE:
        return _DOCUMENT_CACHE[cache_key]
    return None

def _store_in_cache(text_hash: str, ai_hash: str, text: str, google_ai_data: Dict, result: Dict):
    """Store result in cache"""
    cache_key = f"{text_hash}_{ai_hash}"
    
    # Clean cache if too large
    if len(_DOCUMENT_CACHE) >= _CACHE_MAX_SIZE:
        # Remove oldest entries (simple FIFO)
        keys_to_remove = list(_DOCUMENT_CACHE.keys())[:100]
        for key in keys_to_remove:
            del _DOCUMENT_CACHE[key]
    
    _DOCUMENT_CACHE[cache_key] = result

def extract_with_structure_awareness(text: str, field_type: str) -> Tuple[Optional[str], float]:
    """
    Wyciąga dane z uwzględnieniem struktury dokumentu.
    
    Args:
        text: Pełny tekst dokumentu
        field_type: Typ pola do wyciągnięcia
    
    Returns:
        (wartość, poziom_pewności)
    """
    structure = analyze_document_structure(text)
    
    # Definicje gdzie szukać każdego typu danych
    extraction_rules = {
        'supplier_name': {
            'preferred_section': 'header',
            'patterns': [
                r'SPRZEDAWCA:\s*\n\s*([^\n]+?)(?=\n)',
                r'Sprzedawca:\s*\n\s*([^\n]+?)(?=\n)',
                r'^([^\n]+?)\s*\n[^\n]*(?:ul\.|ulica)'  # Pierwsza linia przed adresem
            ]
        },
        'invoice_number': {
            'preferred_section': 'header',
            'patterns': [
                r'FAKTURA\s+(?:VAT\s+)?(?:NR|Nr)\s*[:.]?\s*([^\n]+)',
                r'RACHUNEK\s+(?:NR|Nr)\s*[:.]?\s*([^\n]+)',
                r'Invoice\s+(?:No|Number)\s*[:.]?\s*([^\n]+)'
            ]
        },
        'amount_brutto': {
            'preferred_section': 'footer',
            'patterns': [
                r'(?:RAZEM|SUMA|DO ZAPŁATY)\s*[:.]?\s*([0-9\s,.]+)',
                r'BRUTTO\s*[:.]?\s*([0-9\s,.]+)',
                r'TOTAL\s*[:.]?\s*([0-9\s,.]+)'
            ]
        },
        'payment_date': {
            'preferred_section': 'footer',
            'patterns': [
                r'termin\s+płatności\s*[:.]?\s*(\d{2}[.\-/]\d{2}[.\-/]\d{4})',
                r'płatne\s+do\s*[:.]?\s*(\d{2}[.\-/]\d{2}[.\-/]\d{4})',
                r'due\s+date\s*[:.]?\s*(\d{2}[.\-/]\d{2}[.\-/]\d{4})'
            ]
        }
    }
    
    rules = extraction_rules.get(field_type)
    if not rules:
        return None, 0.0
    
    preferred_section = rules['preferred_section']
    patterns = rules['patterns']
    
    # Najpierw szukaj w preferowanej sekcji
    section_text = structure[preferred_section]['text']
    for pattern in patterns:
        match = re.search(pattern, section_text, re.IGNORECASE)
        if match:
            value = match.group(1).strip()
            confidence = confidence_by_position(field_type, preferred_section, value)
            return value, confidence
    
    # Jeśli nie znaleziono, szukaj w innych sekcjach
    for section_name in ['header', 'body', 'footer']:
        if section_name == preferred_section:
            continue
            
        section_text = structure[section_name]['text']
        for pattern in patterns:
            match = re.search(pattern, section_text, re.IGNORECASE)
            if match:
                value = match.group(1).strip()
                confidence = confidence_by_position(field_type, section_name, value)
                return value, confidence
    
    return None, 0.0

def _parse_document_universal_core(text: str, google_ai_data: Dict = None) -> Dict:
    """
    Główna funkcja parsująca v1.4 - używa wszystkich strategii + pamięć + analiza struktury + ML
    """
    # Wczytaj pamięć
    memory = load_parser_memory()
    
    # NOWE v1.3: Analizuj strukturę dokumentu
    structure = analyze_document_structure(text)
    logger.info(f"🗺️ Struktura dokumentu: header={structure['header']['end']} linii, body={len(structure['body']['lines'])} linii, footer={len(structure['footer']['lines'])} linii")
    
    # 1. Wyciągnij wszystkie liczby
    all_numbers = extract_all_numbers(text)
    
    # 2. Zidentyfikuj role po NIP
    nips = [nip[0] for nip in all_numbers.get('nips', [])]
    roles = identify_role_by_nip(nips)
    
    # 3. Wykryj typ dokumentu
    is_no_vat = detect_no_vat_invoice(text)
    
    # Wykryj różne typy dokumentów
    text_upper = text.upper()
    if 'RACHUNEK NR' in text_upper:
        doc_type = 'Rachunek'
    elif any(phrase in text_upper for phrase in ['FAKTURA ZALICZKOWA', 'ZALICZKOWA', 'ADVANCE INVOICE']):
        doc_type = 'Faktura zaliczkowa'
        logger.info("💰 Universal Parser: Wykryto fakturę zaliczkową!")
    elif any(phrase in text_upper for phrase in ['PROFORMA', 'PRO FORMA']):
        doc_type = 'Proforma'
    else:
        doc_type = 'Faktura'
    
    # 🆕 3.5. Wykryj korekty - automatyczne rozpoznawanie + numer oryginalnej faktury
    is_correction, original_invoice_number = detect_correction_universal(text)
    if is_correction:
        doc_type = 'Korekta'
        logger.info("🔧 Universal Parser: Wykryto fakturę korygującą!")
        if original_invoice_number:
            logger.info(f"📋 Odnosi się do faktury: {original_invoice_number}")
    
    # 4. Znajdź numer dokumentu - NOWE v1.3: Szukaj w headerze
    doc_number, number_confidence = extract_with_structure_awareness(text, 'invoice_number')
    if not doc_number:
        doc_number = extract_invoice_number(text)
        number_confidence = 0.7  # Domyślna pewność dla starej metody
    
    # 5. Znajdź kwoty - użyj standardowej metody (już dobra)
    amounts = contextualize_amounts(text, all_numbers)
    
    # NOWE v1.3: Sprawdź czy kwoty są w footerze (wyższa pewność)
    amounts_confidence = 0.7  # bazowa pewność
    footer_text = structure['footer']['text'].lower()
    if 'razem' in footer_text or 'suma' in footer_text or 'brutto' in footer_text:
        amounts_confidence = 0.95
    
    # 6. Znajdź kontrahenta - NOWE v1.3: Najpierw szukaj w headerze
    kontrahent, supplier_confidence = extract_with_structure_awareness(text, 'supplier_name')
    if not kontrahent:
        kontrahent = extract_supplier_intelligent(text, memory)
        supplier_confidence = 0.8 if kontrahent else 0.0
        
    if not kontrahent:
        # Fallback do standardowej metody
        entities = extract_entities_by_position(text, roles)
        kontrahent = entities.get('kontrahent', '')
        supplier_confidence = 0.6 if kontrahent else 0.0
    
    # Zapisz do pamięci jeśli znaleziono nowego kontrahenta
    if kontrahent and kontrahent not in memory['kontrahenci']:
        memory['kontrahenci'][kontrahent] = {
            'typ': 'osoba_fizyczna' if len(kontrahent.split()) == 2 else 'firma',
            'format': 'rachunek_bez_vat' if is_no_vat else 'faktura',
            'ostatnie_widziane': datetime.now().isoformat()
        }
        save_parser_memory(memory)
        logger.info(f"💾 Zapisano nowego kontrahenta do pamięci: {kontrahent}")
    
    # 7. Znajdź datę wystawienia - NOWE v1.3: Szukaj w headerze
    data_wystawienia = extract_from_section(text, 'header', r'data\s+wystawienia[:\s]*(\d{2}[.\-/]\d{2}[.\-/]\d{4})', re.IGNORECASE)
    if not data_wystawienia:
        # Fallback do starej metody
        for date_text, _, _ in all_numbers.get('dates', []):
            if 'wystawienia' in text[max(0, text.find(date_text)-50):text.find(date_text)].lower():
                data_wystawienia = date_text
                break
    
    # 8. Znajdź termin płatności - NOWE v1.3: Najpierw szukaj w footerze
    payment_date, payment_confidence = extract_with_structure_awareness(text, 'payment_date')
    if not payment_date:
        payment_date = extract_payment_date_universal(text, all_numbers.get('dates', []))
        payment_confidence = 0.7
    
    # Jeśli to względny termin ("X dni"), oblicz datę
    if payment_date and 'dni' in payment_date and data_wystawienia:
        payment_date = parse_relative_payment_term(text, data_wystawienia)
    
    # 🆕 WALIDACJA KOREKTY - napraw błędne kwoty brutto
    netto_amount = amounts.get('netto', 0.0)
    vat_amount = amounts.get('vat', 0.0) 
    brutto_amount = amounts.get('brutto', 0.0)
    
    # 🔧 SERENA ENHANCEMENT: If brutto is 0 or suspicious, use enhanced extraction
    if brutto_amount == 0 or (netto_amount > 0 and brutto_amount < netto_amount):
        try:
            from services.enhanced_brutto_parser import enhance_brutto_extraction
            enhanced_brutto = enhance_brutto_extraction(text, amounts)
            if enhanced_brutto > 0:
                logger.info(f"🔧 SERENA: Enhanced brutto extraction: {brutto_amount} → {enhanced_brutto}")
                brutto_amount = enhanced_brutto
                amounts['brutto'] = enhanced_brutto
        except Exception as e:
            logger.warning(f"⚠️ Enhanced brutto extraction failed: {e}")
    
    # Jeśli to korekta z ujemnymi netto/VAT ale dodatnim brutto - prawdopodobnie błąd
    if doc_type == 'Korekta' and netto_amount < 0 and vat_amount < 0 and brutto_amount > 0:
        calculated_brutto = netto_amount + vat_amount
        logger.warning(f"🔧 KOREKTA MATH FIX: Brutto {brutto_amount} → {calculated_brutto} (netto + VAT)")
        brutto_amount = calculated_brutto
    
    # 9. Złóż wynik z poziomami pewności
    result = {
        'typ': doc_type,
        'numer': doc_number,
        'kontrahent': kontrahent,
        'nip': roles.get('supplier_nip', ''),
        'kwota_netto': netto_amount,
        'vat': vat_amount,
        'brutto': brutto_amount,
        'termin_platnosci': payment_date or 'BRAK',
        'original_invoice_number': original_invoice_number,  # 🆕 Numer oryginalnej faktury dla korekty
        # NOWE v1.3: Poziomy pewności
        'confidence': {
            'overall': round(sum([supplier_confidence, number_confidence, amounts_confidence, payment_confidence]) / 4, 2),
            'kontrahent': supplier_confidence,
            'numer': number_confidence,
            'kwoty': amounts_confidence,
            'termin_platnosci': payment_confidence
        }
    }
    
    # 10. Jeśli mamy dane z Google AI, użyj ich jako fallback
    if google_ai_data:
        for field in result:
            if field != 'confidence' and not result[field] and field in google_ai_data:
                result[field] = google_ai_data[field]
                # Zaktualizuj pewność jeśli użyliśmy Google AI
                if field in result['confidence']:
                    result['confidence'][field] = 0.85  # Google AI ma wysoką pewność
    
    # 11. Dodaj sugestie z pamięci jeśli kontrahent jest znany
    if kontrahent:
        defaults = get_contractor_defaults(kontrahent)
        if defaults.get('suggested'):
            result['sugestie'] = defaults
            logger.info(f"💡 Znaleziono sugestie dla {kontrahent}: {defaults}")
        else:
            # 🚀 CONTEXT7 FALLBACK: Generate intelligent suggestions for unknown contractors
            fallback_suggestions = generate_context7_fallback_suggestions(kontrahent, text, result)
            if fallback_suggestions:
                result['sugestie'] = fallback_suggestions
                logger.info(f"🤖 CONTEXT7: Generated fallback sugestie dla {kontrahent}: {fallback_suggestions}")
    
    # 12. NOWE v1.4: Zastosuj nauczoną wiedzę 
    improved_data, confidence_updates = apply_learned_knowledge(text, result)
    
    # Zaktualizuj dane jeśli coś poprawiono
    data_improved = False
    for field, new_value in improved_data.items():
        if field in result and str(result[field]) != str(new_value):
            logger.info(f"🎓 ML poprawia {field}: '{result[field]}' → '{new_value}'")
            result[field] = new_value
            data_improved = True
            # Zaktualizuj pewność
            if field in confidence_updates and field in result['confidence']:
                result['confidence'][field] = confidence_updates[field]
    
    if data_improved:
        # Przelicz ogólną pewność
        confidence_values = [v for k, v in result['confidence'].items() if k != 'overall' and isinstance(v, (int, float))]
        if confidence_values:
            result['confidence']['overall'] = round(sum(confidence_values) / len(confidence_values), 2)
        logger.info(f"✅ Machine Learning poprawił dane! Nowa pewność: {result['confidence']['overall']}")
    
    # 13. NOWE v1.3: Jeśli ogólna pewność < 0.6, zaloguj ostrzeżenie
    if result['confidence']['overall'] < 0.6:
        logger.warning(f"⚠️ Niska pewność parsowania: {result['confidence']['overall']}. Sprawdź ręcznie.")
    
    # 14. NOWE v1.4: Dodaj statystyki uczenia
    learning_stats = get_learning_stats()
    if learning_stats['total_corrections'] > 0:
        result['learning_info'] = {
            'total_learned': learning_stats['total_suppliers_learned'],
            'accuracy': learning_stats['average_success_rate']
        }
    
    logger.info(f"📊 Universal Parser v1.4 Result: {result}")
    logger.info(f"🎯 Poziomy pewności: {result['confidence']}")
    
    return result


def generate_context7_fallback_suggestions(kontrahent: str, text: str, result: Dict) -> Dict:
    """
    🚀 CONTEXT7 FALLBACK: Generate intelligent category suggestions for unknown contractors
    Uses real categories and locations from system_memory.json instead of hardcoded patterns
    """
    import re
    from typing import Dict, Optional
    
    # ✅ LOAD REAL CATEGORIES AND LOCATIONS FROM SYSTEM MEMORY
    try:
        from services.system_memory import get_system_memory
        memory = get_system_memory()
        real_categories = [cat['name'] for cat in memory.get_kategorie() if cat.get('name')]
        real_locations = [loc.nazwa for loc in memory.get_lokale() if hasattr(loc, 'nazwa')]
        logger.info(f"🎯 Using {len(real_categories)} real categories and {len(real_locations)} real locations from system memory")
    except Exception as e:
        logger.warning(f"⚠️ Failed to load system memory, falling back to hardcoded: {e}")
        real_categories = ['Wyposażenie', 'Czynsz franczyza', 'Media', 'Koszty centrala', 'Wynagrodzenia', 'Instrumenty']
        real_locations = ['CENTRALA']
    
    # Pattern-based category mapping using REAL categories from system memory
    # Only use categories that actually exist in the system
    category_patterns = {}
    
    # Build patterns only for categories that exist in system_memory.json
    if 'Koszty centrala' in real_categories:
        category_patterns['Koszty centrala'] = [
            r'media\s*expert', r'allegro', r'amazon', r'zalando', r'rtv\s*euro', r'agd',
            r'elektronika', r'komputery', r'biurowe', r'office', r'papiernia', r'materiały biurowe',
            r'sieć', r'internet', r'hosting', r'domain', r'software', r'licencj', r'adobe',
            r'microsoft', r'google', r'apple', r'telefon', r'gsm', r'orange', r'play', r'plus',
            r't-mobile', r'era', r'smartfon', r'laptop', r'monitor'
        ]
    
    if 'Wyposażenie' in real_categories:
        category_patterns['Wyposażenie'] = [
            r'bechcicki', r'castorama', r'leroy\s*merlin', r'obi', r'bricomarche', r'praktiker',
            r'budowlan', r'cement', r'piasek', r'żwir', r'cegła', r'blok', r'stal', r'drewno',
            r'farba', r'lakier', r'klej', r'śruby', r'gwoździe', r'narzędzi', r'wiertło',
            r'profile?', r'kątownik', r'rury', r'instalac', r'elektryczn', r'hydrauliczn',
            r'instalator', r'elektryk', r'hydraulik', r'budowa', r'remont'
        ]
    
    if 'Media' in real_categories:
        category_patterns['Media'] = [
            r'orlen', r'bp', r'shell', r'circle\s*k', r'lotos', r'moya', r'auchan\s*drive',
            r'paliw', r'benzyn', r'diesel', r'olej\s*napędowy', r'gaz', r'lpg', r'stacj[aei]',
            r'prąd', r'energia', r'elektryczna', r'gaz', r'woda', r'kanalizacja', r'śmieci',
            r'pge', r'enea', r'energa', r'tauron'
        ]
    
    if 'Instrumenty' in real_categories:
        category_patterns['Instrumenty'] = [
            r'uber', r'bolt', r'taxi', r'przewóz', r'transport', r'spedyc', r'logistyk',
            r'kurier', r'poczta', r'dhl', r'ups', r'fedex', r'dpd', r'paczkomat',
            r'przesył', r'dostaw', r'fracht'
        ]
    
    if 'Inne' in real_categories:
        category_patterns['Inne'] = [
            r'facebook', r'google\s*ads', r'reklam', r'marketing', r'social\s*media',
            r'influencer', r'kampania', r'promocj', r'grafik', r'design', r'strona\s*internetowa',
            r'www', r'seo', r'sem', r'adwords', r'analytics'
        ]
    
    # Business type patterns
    business_patterns = {
        'retail': r'sp\.\s*z\s*o\.?o\.?|s\.?a\.?|sklep|market|centrum|galeria',
        'manufacturing': r'produkcj|wytwórn|fabryka|zakład',
        'service': r'serwis|usług|konsulting|doradztwo',
        'construction': r'budowlan|konstrukcyjn|architekton|projekto'
    }
    
    # Use first real category as default, or fallback
    default_category = real_categories[0] if real_categories else 'Koszty centrala'
    default_location = real_locations[0] if real_locations else 'CENTRALA'
    
    suggestions = {
        'suggested': True,
        'confidence': 0.6,  # Medium confidence for AI suggestions
        'source': 'context7_ai',
        'kategoria': default_category,
        'lokal': default_location,
        'typ_kosztu': 'Zmienny'  # Default
    }
    
    # Enhanced pattern matching
    search_text = f"{kontrahent} {text}".lower()
    
    # 1. Match by contractor name and invoice content
    best_category = default_category
    best_confidence = 0.4
    
    for category, patterns in category_patterns.items():
        matches = 0
        for pattern in patterns:
            if re.search(pattern, search_text, re.IGNORECASE):
                matches += 1
        
        if matches > 0:
            confidence = min(0.9, 0.5 + (matches * 0.1))
            if confidence > best_confidence:
                best_category = category
                best_confidence = confidence
    
    suggestions['kategoria'] = best_category
    suggestions['confidence'] = best_confidence
    
    # 2. Determine cost type based on amount
    brutto = result.get('brutto', 0)
    if isinstance(brutto, (int, float)):
        if brutto > 5000:
            suggestions['typ_kosztu'] = 'Stały'
            suggestions['confidence'] += 0.1
        elif brutto < 100:
            suggestions['typ_kosztu'] = 'Drobne'
        else:
            suggestions['typ_kosztu'] = 'Zmienny'
    
    # 3. Advanced business intelligence - using ONLY real categories
    if re.search(r'media\s*expert|rtv|agd|elektronik', search_text, re.IGNORECASE):
        if 'Koszty centrala' in real_categories:
            suggestions.update({
                'kategoria': 'Koszty centrala',
                'typ_kosztu': 'Zmienny',
                'confidence': 0.9,
                'reasoning': 'Electronics/appliance retailer'
            })
    elif re.search(r'bechcicki|budowlan|material|cement|farba', search_text, re.IGNORECASE):
        if 'Remont' in real_categories:
            suggestions.update({
                'kategoria': 'Remont',
                'typ_kosztu': 'Zmienny',
                'confidence': 0.9,
                'reasoning': 'Construction materials supplier - Bechcicki materials'
            })
        elif 'Wyposażenie' in real_categories:
            # Fallback to Wyposażenie if Remont not available
            suggestions.update({
                'kategoria': 'Wyposażenie',
                'typ_kosztu': 'Zmienny',
                'confidence': 0.8,
                'reasoning': 'Construction materials supplier (fallback to Wyposażenie)'
            })
    elif re.search(r'orlen|shell|bp|paliw|benzyn', search_text, re.IGNORECASE):
        if 'Media' in real_categories:
            suggestions.update({
                'kategoria': 'Media',
                'typ_kosztu': 'Zmienny',
                'confidence': 0.95,
                'reasoning': 'Fuel/energy station'
            })
        elif 'Inne' in real_categories:
            suggestions.update({
                'kategoria': 'Inne',
                'typ_kosztu': 'Zmienny',
                'confidence': 0.85,
                'reasoning': 'Fuel station (fallback category)'
            })
    
    # 3.5. Smart location suggestion based on contractor patterns
    if real_locations and len(real_locations) > 1:
        # Try to match location patterns in contractor name or invoice text
        for location in real_locations:
            if hasattr(location, 'nazwa'):
                location_name = location.nazwa
            else:
                location_name = str(location)
            
            # Extract city from location name (e.g., "Warszawa, Bacha 2" -> "Warszawa")
            city_match = re.match(r'^([^,]+)', location_name)
            if city_match:
                city = city_match.group(1).strip()
                if city.lower() in search_text.lower():
                    suggestions['lokal'] = location_name
                    suggestions['confidence'] += 0.1
                    suggestions['reasoning'] = f"Location matched: {city}"
                    break
    
    # 4. Document type intelligence
    if result.get('is_paragon'):
        suggestions['typ_kosztu'] = 'Drobne'
        suggestions['confidence'] *= 0.9  # Slightly lower confidence for receipts
    
    # Log the suggestions for debugging
    logger.info(f"🤖 CONTEXT7 suggestions for '{kontrahent}': kategoria={suggestions['kategoria']}, lokal={suggestions['lokal']}, confidence={suggestions['confidence']}")
    
    # Only return suggestions if we have reasonable confidence
    if suggestions['confidence'] >= 0.5:
        return suggestions
    
    return None


@performance_timer
def parse_document_universal(text: str, google_ai_data: Dict = None) -> Dict:
    """
    Zoptymalizowana funkcja parsująca z cache layer
    
    Implementuje:
    - LRU Cache dla max 1000 dokumentów
    - Performance monitoring
    - Cache statistics
    - Fallback error handling
    
    Args:
        text: Tekst dokumentu do parsowania
        google_ai_data: Opcjonalne dane z Google AI
        
    Returns:
        Dict z wyparsowanymi danymi + cache info
    """
    start_time = time.time()
    
    # Generuj klucze cache
    text_hash = hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]
    ai_data_str = json.dumps(google_ai_data, sort_keys=True) if google_ai_data else ""
    ai_hash = hashlib.sha256(ai_data_str.encode('utf-8')).hexdigest()[:8] if ai_data_str else ""
    
    # Sprawdź cache
    logger.info(f"🔍 Cache lookup for document hash: {text_hash}")
    cached_result = _get_from_cache(text_hash, ai_hash, text, google_ai_data)
    
    if cached_result is not None:
        # Cache HIT
        CACHE_STATS['hits'] += 1
        execution_time = time.time() - start_time
        CACHE_STATS['total_time_saved'] += max(0, 2.0 - execution_time)  # Zakładamy że średni czas to 2s
        
        # Dodaj cache info do rezultatu
        cached_result['cache_info'] = {
            'cache_hit': True,
            'cache_key': f"{text_hash}_{ai_hash}",
            'execution_time': execution_time
        }
        
        logger.info(f"✅ Cache HIT! Parsed in {execution_time:.3f}s")
        return cached_result
        
    # Cache MISS - wykonaj parsowanie
    CACHE_STATS['misses'] += 1
    logger.info("⭕ Cache MISS. Direct parsing")
    
    try:
        result = _parse_document_universal_core(text, google_ai_data)
        execution_time = time.time() - start_time
        
        # Store in cache
        _store_in_cache(text_hash, ai_hash, text, google_ai_data, result)
        
        result['cache_info'] = {
            'cache_hit': False,
            'execution_time': execution_time
        }
        
        logger.info(f"⭕ Cache MISS. Direct parsing in {execution_time:.3f}s")
        return result
            
    except Exception as parse_error:
        # Ostateczny fallback - zwróć podstawowe dane
        logger.error(f"❌ Critical parsing error: {parse_error}")
        execution_time = time.time() - start_time
        
        return {
            'typ': 'Nieznany',
            'numer': '',
            'kontrahent': '',
            'nip': '',
            'kwota_netto': 0.0,
            'vat': 0.0,
            'brutto': 0.0,
            'termin_platnosci': 'BRAK',
            'confidence': {'overall': 0.0},
            'error': f"Critical parsing failure: {parse_error}",
            'cache_info': {
                'cache_hit': False,
                'execution_time': execution_time,
                'fallback_used': True
            }
        }


def robust_universal_parse(text: str, google_ai_data: Dict = None, max_retries: int = 3) -> Dict:
    """
    Robustna funkcja parsująca z fallback strategies i retry mechanism
    
    Strategia:
    1. Spróbuj standardowego parsowania
    2. Przy błędzie, spróbuj uproszczonego parsowania
    3. Przy kolejnym błędzie, zwróć minimalne dane
    4. Wszystko z retry mechanism
    
    Args:
        text: Tekst dokumentu
        google_ai_data: Opcjonalne dane z Google AI
        max_retries: Maksymalna liczba prób
        
    Returns:
        Dict z wyparsowanymi danymi
    """
    errors = []
    
    for attempt in range(max_retries):
        try:
            logger.info(f"🔄 Robust parsing attempt {attempt + 1}/{max_retries}")
            
            if attempt == 0:
                # Pierwsza próba - standardowe parsowanie
                result = parse_document_universal(text, google_ai_data)
                
                # Sprawdź czy wynik jest sensowny
                if _validate_parsing_result(result):
                    logger.info("✅ Standard parsing succeeded")
                    result['parsing_attempts'] = attempt + 1
                    return result
                else:
                    raise ValueError("Parsing result validation failed")
                    
            elif attempt == 1:
                # Druga próba - uproszczone parsowanie (bez Google AI)
                logger.info("⚠️ Trying simplified parsing (no Google AI)")
                result = parse_document_universal(text, None)
                
                if _validate_parsing_result(result, strict=False):
                    logger.info("✅ Simplified parsing succeeded")
                    result['parsing_attempts'] = attempt + 1
                    result['fallback_used'] = 'simplified'
                    return result
                else:
                    raise ValueError("Simplified parsing result validation failed")
                    
            else:
                # Trzecia próba - emergency fallback
                logger.info("🚨 Emergency fallback parsing")
                result = _emergency_fallback_parse(text)
                result['parsing_attempts'] = attempt + 1
                result['fallback_used'] = 'emergency'
                return result
                
        except Exception as e:
            error_msg = f"Attempt {attempt + 1} failed: {str(e)}"
            errors.append(error_msg)
            logger.warning(f"❌ {error_msg}")
            
            if attempt < max_retries - 1:
                import time
                time.sleep(0.1 * (attempt + 1))  # Progresywne opóźnienie
    
    # Wszystkie próby nie powiodły się
    logger.error(f"💥 All {max_retries} parsing attempts failed")
    return {
        'typ': 'Błąd parsowania',
        'numer': '',
        'kontrahent': '',
        'nip': '',
        'kwota_netto': 0.0,
        'vat': 0.0,
        'brutto': 0.0,
        'termin_platnosci': 'BRAK',
        'confidence': {'overall': 0.0},
        'error': f"All parsing attempts failed: {'; '.join(errors)}",
        'parsing_attempts': max_retries,
        'fallback_used': 'total_failure'
    }


def _validate_parsing_result(result: Dict, strict: bool = True) -> bool:
    """
    Waliduje wynik parsowania
    
    Args:
        result: Wynik parsowania
        strict: Czy stosować ścisłą walidację
        
    Returns:
        True jeśli wynik jest OK
    """
    if not result or not isinstance(result, dict):
        return False
    
    # Sprawdź czy brakuje kluczowych błędów
    if 'error' in result:
        return False
    
    # Sprawdź podstawowe pola
    required_fields = ['typ', 'kontrahent', 'brutto']
    for field in required_fields:
        if field not in result:
            return False
    
    if strict:
        # Ścisła walidacja
        if not result.get('kontrahent'):
            return False
        
        if not result.get('brutto') or result['brutto'] <= 0:
            return False
        
        # Sprawdź confidence
        confidence = result.get('confidence', {})
        if isinstance(confidence, dict):
            overall_conf = confidence.get('overall', 0)
            if overall_conf < 0.3:  # Minimalna akceptowalna pewność
                return False
    
    return True


def _emergency_fallback_parse(text: str) -> Dict:
    """
    Emergency fallback - wyciąga tylko podstawowe informacje
    """
    logger.info("🚨 EMERGENCY FALLBACK: Extracting basic information only")
    
    result = {
        'typ': 'Dokument',
        'numer': '',
        'kontrahent': '',
        'nip': '',
        'kwota_netto': 0.0,
        'vat': 0.0,
        'brutto': 0.0,
        'termin_platnosci': 'BRAK',
        'confidence': {'overall': 0.2},
        'emergency_fallback': True
    }
    
    try:
        # Spróbuj znaleźć jakąkolwiek kwotę
        import re
        amounts = re.findall(r'(\d{1,6}[.,]\d{2})', text)
        if amounts:
            # Weź największą kwotę jako brutto
            parsed_amounts = []
            for amount_str in amounts:
                try:
                    amount = float(amount_str.replace(',', '.'))
                    parsed_amounts.append(amount)
                except:
                    continue
            
            if parsed_amounts:
                result['brutto'] = max(parsed_amounts)
                result['confidence']['overall'] = 0.4
        
        # Spróbuj znaleźć jakąkolwiek nazwę (pierwsza linia z literami)
        lines = text.split('\n')
        for line in lines[:10]:
            line = line.strip()
            if len(line) > 5 and any(c.isalpha() for c in line):
                if not any(word in line.lower() for word in ['faktura', 'rachunek', 'data', 'nip']):
                    result['kontrahent'] = line[:50]  # Maksymalnie 50 znaków
                    break
        
        # Spróbuj określić typ dokumentu
        text_lower = text.lower()
        if 'faktura' in text_lower:
            result['typ'] = 'Faktura'
        elif 'rachunek' in text_lower:
            result['typ'] = 'Rachunek'
        elif 'korekta' in text_lower:
            result['typ'] = 'Korekta'
            
    except Exception as e:
        logger.warning(f"⚠️ Emergency fallback extraction failed: {e}")
    
    return result


# ========== PERFORMANCE MONITORING FUNCTIONS ==========

def get_parser_performance_stats() -> Dict:
    """
    Zwraca kompleksowe statystyki wydajności parsera
    """
    cache_stats = get_cache_stats()
    
    # Sprawdź dostępność enhanced extractor stats
    try:
        from services.enhanced_amount_extractor import get_enhanced_extractor_stats
        enhanced_stats = get_enhanced_extractor_stats()
    except ImportError:
        enhanced_stats = {'cache_size': 0, 'cache_max_size': 0}
    
    # Sprawdź learning stats
    learning_stats = get_learning_stats()
    
    return {
        'universal_parser_cache': cache_stats,
        'enhanced_extractor_cache': enhanced_stats,
        'machine_learning': learning_stats,
        'memory_paths': {
            'primary_memory': PARSER_MEMORY_FILE,
            'local_memory': LOCAL_PARSER_MEMORY_FILE,
            'cache_memory': CACHE_PARSER_MEMORY_FILE,
            'primary_learning': PARSER_LEARNING_FILE,
            'local_learning': LOCAL_PARSER_LEARNING_FILE,
            'cache_learning': CACHE_PARSER_LEARNING_FILE
        },
        'system_health': {
            'cache_directory_exists': os.path.exists(CACHE_DIR),
            'memory_files_accessible': any([
                os.path.exists(PARSER_MEMORY_FILE),
                os.path.exists(LOCAL_PARSER_MEMORY_FILE),
                os.path.exists(CACHE_PARSER_MEMORY_FILE)
            ]),
            'learning_files_accessible': any([
                os.path.exists(PARSER_LEARNING_FILE),
                os.path.exists(LOCAL_PARSER_LEARNING_FILE),
                os.path.exists(CACHE_PARSER_LEARNING_FILE)
            ])
        }
    }

def reset_all_parser_stats():
    """Resetuje wszystkie statystyki parsera"""
    reset_cache_stats()
    
    try:
        from services.enhanced_amount_extractor import clear_enhanced_extractor_cache
        clear_enhanced_extractor_cache()
    except ImportError:
        pass
    
    logger.info("🔄 All parser statistics reset")

def log_parsing_performance(text_length: int, execution_time: float, cache_hit: bool, method: str):
    """
    Loguje szczegóły wydajności parsowania
    """
    chars_per_second = text_length / execution_time if execution_time > 0 else 0
    
    logger.info(f"📊 PERFORMANCE: {text_length} chars in {execution_time:.3f}s "
               f"({chars_per_second:.0f} chars/s) - "
               f"Cache: {'HIT' if cache_hit else 'MISS'} - "
               f"Method: {method}")

@performance_timer  
def benchmark_parser_performance(test_texts: List[str], iterations: int = 3) -> Dict:
    """
    Benchmark wydajności parsera na zestawie testowych tekstów
    
    Args:
        test_texts: Lista tekstów do testowania
        iterations: Liczba iteracji każdego testu
        
    Returns:
        Dict z wynikami benchmarku
    """
    results = {
        'total_tests': len(test_texts) * iterations,
        'total_time': 0.0,
        'cache_hits': 0,
        'cache_misses': 0,
        'successful_parses': 0,
        'failed_parses': 0,
        'average_time_per_document': 0.0,
        'throughput_docs_per_second': 0.0,
        'details': []
    }
    
    logger.info(f"🏁 Starting parser benchmark: {len(test_texts)} texts × {iterations} iterations")
    
    for i, text in enumerate(test_texts):
        for iteration in range(iterations):
            start_time = time.time()
            
            try:
                result = parse_document_universal(text)
                execution_time = time.time() - start_time
                
                results['total_time'] += execution_time
                results['successful_parses'] += 1
                
                # Check if it was a cache hit
                cache_hit = result.get('cache_info', {}).get('cache_hit', False)
                if cache_hit:
                    results['cache_hits'] += 1
                else:
                    results['cache_misses'] += 1
                
                results['details'].append({
                    'text_id': i,
                    'iteration': iteration,
                    'execution_time': execution_time,
                    'cache_hit': cache_hit,
                    'confidence': result.get('confidence', {}).get('overall', 0),
                    'kontrahent_found': bool(result.get('kontrahent')),
                    'amount_found': bool(result.get('brutto', 0) > 0)
                })
                
            except Exception as e:
                execution_time = time.time() - start_time
                results['total_time'] += execution_time
                results['failed_parses'] += 1
                
                results['details'].append({
                    'text_id': i,
                    'iteration': iteration,
                    'execution_time': execution_time,
                    'error': str(e),
                    'cache_hit': False
                })
    
    # Calculate final statistics
    if results['total_tests'] > 0:
        results['average_time_per_document'] = results['total_time'] / results['total_tests']
        results['throughput_docs_per_second'] = results['total_tests'] / results['total_time']
    
    results['cache_hit_rate'] = (results['cache_hits'] / results['total_tests'] * 100) if results['total_tests'] > 0 else 0
    results['success_rate'] = (results['successful_parses'] / results['total_tests'] * 100) if results['total_tests'] > 0 else 0
    
    logger.info(f"🏆 Benchmark completed: {results['success_rate']:.1f}% success rate, "
               f"{results['cache_hit_rate']:.1f}% cache hit rate, "
               f"{results['throughput_docs_per_second']:.1f} docs/sec")
    
    return results

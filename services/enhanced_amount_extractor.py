"""
🚀 Enhanced Amount Extractor for Fakturnik
Inteligentne wyciąganie kwot z sekcji podsumowania faktur

Author: Claude Code with Context7 Analysis  
Version: 1.0
Date: 2025-08-18
"""

import re
import logging
from typing import Dict, Optional, Tuple, List
from decimal import Decimal

logger = logging.getLogger(__name__)

def extract_summary_amounts(text: str) -> Dict[str, any]:
    """
    Ekstraktuje kwoty z faktury z priorytetem dla sekcji podsumowania.
    
    Strategia 5-poziomowa:
    1. Sekcje RAZEM/SUMA/DO ZAPŁATY (confidence: 0.95-0.98)
    2. Analiza struktury dokumentu - footer (confidence: 0.85-0.90) 
    3. Wzorce z etykietami BRUTTO/NETTO/VAT (confidence: 0.75-0.85)
    4. Wzorce tabel 3-kolumnowych (confidence: 0.70-0.75)
    5. Fallback heurystyczny - największa ważona kwota (confidence: 0.50-0.65)
    
    Returns:
        Dict z kluczami: kwota_netto, vat, brutto, confidence, method, context
    """
    logger.info("🔍 ENHANCED EXTRACTOR: Starting summary amount extraction")
    
    # Wyczyść tekst
    text = text.strip()
    
    # Poziom 1: Sekcje podsumowania z najwyższym priorytetem
    result = _extract_summary_sections(text)
    if result['confidence'] >= 0.95:
        logger.info(f"✅ L1: Summary sections found - confidence: {result['confidence']}")
        return result
    
    # Poziom 2: Analiza struktury footer
    result = _extract_footer_structure(text)
    if result['confidence'] >= 0.85:
        logger.info(f"✅ L2: Footer structure found - confidence: {result['confidence']}")
        return result
        
    # Poziom 3: Wzorce z etykietami
    result = _extract_labeled_amounts(text)
    if result['confidence'] >= 0.75:
        logger.info(f"✅ L3: Labeled amounts found - confidence: {result['confidence']}")
        return result
        
    # Poziom 4: Wzorce tabelowe
    result = _extract_table_patterns(text)  
    if result['confidence'] >= 0.70:
        logger.info(f"✅ L4: Table patterns found - confidence: {result['confidence']}")
        return result
        
    # Poziom 5: Fallback heurystyczny
    result = _extract_heuristic_fallback(text)
    logger.info(f"⚠️ L5: Fallback used - confidence: {result['confidence']}")
    
    # Cache the result for future use
    _cache_result(text, result)
    return result

def _extract_summary_sections(text: str) -> Dict[str, any]:
    """Poziom 1: Sekcje RAZEM/SUMA/DO ZAPŁATY"""
    
    # Wzorce wysokiego priorytetu
    high_priority_patterns = [
        (r'RAZEM\s+DO\s+ZAPŁATY[:\s]*([0-9\s,.]+)', 0.98, 'razem_do_zaplaty'),
        (r'DO\s+ZAPŁATY[:\s]*([0-9\s,.]+)', 0.97, 'do_zaplaty'),
        (r'SUMA[:\s]*([0-9\s,.]+)', 0.96, 'suma'),
        (r'RAZEM[:\s]*([0-9\s,.]+)', 0.96, 'razem'),
        (r'PODSUMOWANIE[:\s]*([0-9\s,.]+)', 0.94, 'podsumowanie')
    ]
    
    for pattern, confidence, method in high_priority_patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            amount_str = match.group(1)
            brutto = _parse_polish_amount(amount_str)
            if brutto and brutto > 0:
                # Spróbuj znaleźć powiązane netto i VAT w pobliżu
                context_start = max(0, match.start() - 200)
                context_end = min(len(text), match.end() + 200) 
                context = text[context_start:context_end]
                
                netto, vat = _find_related_amounts(context, brutto)
                
                return {
                    'kwota_netto': netto,
                    'vat': vat, 
                    'brutto': brutto,
                    'confidence': confidence,
                    'method': method,
                    'context': context[:100]
                }
    
    return {'confidence': 0.0}

def _extract_footer_structure(text: str) -> Dict[str, any]:
    """Poziom 2: Analiza struktury dokumentu - footer"""
    
    # Podziel tekst na linie i weź ostatnie 30%
    lines = text.split('\n')
    footer_start = int(len(lines) * 0.7)  # Ostatnie 30% dokumentu
    footer_text = '\n'.join(lines[footer_start:])
    
    # Szukaj wzorca trzech kwot w footer (netto, vat, brutto)
    three_amounts_pattern = r'([0-9\s,.]+ (?:zł|PLN)?)\s*([0-9\s,.]+ (?:zł|PLN)?)\s*([0-9\s,.]+ (?:zł|PLN)?)'
    matches = re.findall(three_amounts_pattern, footer_text, re.IGNORECASE)
    
    for match in matches:
        amounts = []
        for amt_str in match:
            amt = _parse_polish_amount(amt_str)
            if amt and amt > 0:
                amounts.append(amt)
        
        if len(amounts) == 3:
            # Sortuj i przypisz: najmniejsza=netto, największa=brutto, środkowa=vat 
            sorted_amounts = sorted(amounts)
            netto, vat, brutto = sorted_amounts[0], sorted_amounts[1], sorted_amounts[2]
            
            # Sprawdź czy suma netto+vat ≈ brutto (±5%)
            if abs((netto + vat) - brutto) / brutto <= 0.05:
                return {
                    'kwota_netto': netto,
                    'vat': vat,
                    'brutto': brutto,
                    'confidence': 0.88,
                    'method': 'footer_three_amounts_table',
                    'context': match[0][:100]
                }
    
    return {'confidence': 0.0}

def _extract_labeled_amounts(text: str) -> Dict[str, any]:
    """Poziom 3: Wzorce z etykietami BRUTTO/NETTO/VAT"""
    
    # Wzorce z etykietami
    labeled_patterns = [
        (r'(?:BRUTTO|brutto)[:\s]*([0-9\s,.]+)', 'brutto'),
        (r'(?:NETTO|netto)[:\s]*([0-9\s,.]+)', 'netto'),
        (r'(?:VAT|vat)[:\s]*([0-9\s,.]+)', 'vat')
    ]
    
    found_amounts = {}
    
    for pattern, key in labeled_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            # Weź ostatnie wystąpienie (najbliżej końca dokumentu)
            amount_str = matches[-1]
            amount = _parse_polish_amount(amount_str)
            if amount and amount > 0:
                found_amounts[key] = amount
    
    # Jeśli mamy co najmniej brutto
    if 'brutto' in found_amounts:
        return {
            'kwota_netto': found_amounts.get('netto', None),
            'vat': found_amounts.get('vat', None),
            'brutto': found_amounts['brutto'],
            'confidence': 0.82,
            'method': 'labeled_amounts',
            'context': 'labeled_patterns'
        }
    
    return {'confidence': 0.0}

def _extract_table_patterns(text: str) -> Dict[str, any]:
    """Poziom 4: Wzorce tabel 3-kolumnowych"""
    
    # Wzorzec linii z trzema kolumnami kwot
    table_line_pattern = r'^.*?([0-9\s,.]+)\s+([0-9\s,.]+)\s+([0-9\s,.]+)\s*$'
    lines = text.split('\n')
    
    best_match = None
    best_score = 0
    
    for line in reversed(lines[-20:]):  # Sprawdź ostatnie 20 linii
        match = re.match(table_line_pattern, line.strip())
        if match:
            amounts = []
            for amt_str in match.groups():
                amt = _parse_polish_amount(amt_str)
                if amt and amt > 0:
                    amounts.append(amt)
            
            if len(amounts) == 3:
                # Oceniaj wiarygodność na podstawie sumy netto+vat=brutto
                sorted_amounts = sorted(amounts)
                netto, vat, brutto = sorted_amounts[0], sorted_amounts[1], sorted_amounts[2]
                
                if abs((netto + vat) - brutto) / brutto <= 0.05:
                    score = 0.75 - (abs((netto + vat) - brutto) / brutto) * 0.1
                    if score > best_score:
                        best_match = (netto, vat, brutto, line)
                        best_score = score
    
    if best_match:
        return {
            'kwota_netto': best_match[0],
            'vat': best_match[1], 
            'brutto': best_match[2],
            'confidence': best_score,
            'method': 'table_pattern',
            'context': best_match[3][:100]
        }
    
    return {'confidence': 0.0}

def _extract_heuristic_fallback(text: str) -> Dict[str, any]:
    """Poziom 5: Fallback heurystyczny - największa ważona kwota"""
    
    # Znajdź wszystkie kwoty w tekście
    matches = COMPILED_PATTERNS['amounts'].findall(text)
    
    amounts_with_weights = []
    
    for match in matches:
        amount = _parse_polish_amount(match)
        if amount and amount > 10:  # Ignoruj bardzo małe kwoty
            
            # Waga bazująca na pozycji w dokumencie (końcowe linie = wyższa waga)
            position_in_text = text.find(match) / len(text)
            position_weight = position_in_text * 0.5 + 0.5  # 0.5-1.0
            
            # Waga bazująca na kontekście
            context_start = max(0, text.find(match) - 50)
            context_end = min(len(text), text.find(match) + 50)
            context = text[context_start:context_end].lower()
            
            context_weight = 1.0
            if any(word in context for word in ['razem', 'suma', 'zapłaty', 'brutto']):
                context_weight = 1.5
            if any(word in context for word in ['pozycja', 'lp.', 'ilość']):
                context_weight = 0.5
            
            total_weight = position_weight * context_weight
            amounts_with_weights.append((amount, total_weight, match))
    
    if amounts_with_weights:
        # Sortuj według wagi i weź najwyższą
        amounts_with_weights.sort(key=lambda x: x[1], reverse=True)
        best_amount, weight, context = amounts_with_weights[0]
        
        confidence = min(0.65, 0.4 + weight * 0.25)  # Max 0.65 dla fallback
        
        return {
            'kwota_netto': None,
            'vat': None,
            'brutto': best_amount,
            'confidence': confidence, 
            'method': 'heuristic_weighted_highest',
            'context': context
        }
    
    return {
        'kwota_netto': None,
        'vat': None,
        'brutto': None,
        'confidence': 0.0,
        'method': 'no_amounts_found',
        'context': 'empty'
    }

def _cache_result(text: str, result: Dict[str, any]):
    """Cache the parsing result"""
    text_hash = _get_text_hash(text)
    cached_result = CachedResult(
        kwota_netto=result.get('kwota_netto'),
        vat=result.get('vat'),
        brutto=result.get('brutto'),
        confidence=result.get('confidence', 0.0),
        method=result.get('method', 'unknown'),
        context=result.get('context', ''),
        timestamp=time.time()
    )
    _AMOUNT_CACHE[text_hash] = cached_result

def _find_related_amounts(context: str, target_brutto: float) -> Tuple[Optional[float], Optional[float]]:
    """Znajdź powiązane kwoty netto i VAT w kontekście"""
    
    amounts = []
    matches = COMPILED_PATTERNS['amounts'].findall(context)
    
    for match in matches:
        amount = _parse_polish_amount(match)
        if amount and amount > 0 and amount != target_brutto:
            amounts.append(amount)
    
    if len(amounts) >= 2:
        # Sortuj kwoty
        amounts.sort()
        
        # Spróbuj różnych kombinacji netto+vat=brutto
        for i, netto in enumerate(amounts):
            for j, vat in enumerate(amounts[i+1:], i+1):
                if abs((netto + vat) - target_brutto) / target_brutto <= 0.05:
                    return netto, vat
    
    return None, None

def _parse_polish_amount(amount_str: str) -> Optional[float]:
    """Parsuje polską kwotę w różnych formatach"""
    if not amount_str:
        return None
    
    # Usuń jednostki i białe znaki
    cleaned = re.sub(r'(?:zł|PLN|EUR)', '', amount_str, flags=re.IGNORECASE)
    cleaned = cleaned.strip()
    
    # Usuń spacje (separator tysięcy)
    cleaned = cleaned.replace(' ', '')
    
    # Zastąp polską przecinek na kropkę dziesiętną
    if ',' in cleaned and '.' in cleaned:
        # Format 1.234,56 - usuń kropkę, zamień przecinek
        cleaned = cleaned.replace('.', '').replace(',', '.')
    elif ',' in cleaned:
        # Format 1234,56 - zamień przecinek
        cleaned = cleaned.replace(',', '.')
    
    try:
        return float(cleaned)
    except (ValueError, TypeError):
        return None


def get_enhanced_extractor_stats() -> Dict[str, any]:
    """Zwraca statystyki enhanced extractor cache"""
    return {
        'cache_size': len(_AMOUNT_CACHE),
        'cache_max_size': CACHE_MAX_SIZE,
        'cache_ttl_hours': CACHE_TTL / 3600,
        'oldest_entry_age_seconds': min([time.time() - result.timestamp for result in _AMOUNT_CACHE.values()]) if _AMOUNT_CACHE else 0
    }

def clear_enhanced_extractor_cache():
    """Wyczyść cache enhanced extractor"""
    global _AMOUNT_CACHE
    _AMOUNT_CACHE = {}
    logger.info("🔄 Enhanced Amount Extractor cache cleared")


# Test function dla developmentu
if __name__ == "__main__":
    # Test 1 - Faktura z sekcją RAZEM
    test_text1 = """
    Lp. Nazwa towaru    Netto    VAT     Brutto
    1.  Materiały       800.00   184.00  984.00
    2.  Usługa          200.00   46.00   246.00
    
    RAZEM DO ZAPŁATY: 1230.00 PLN
    """
    
    result1 = extract_summary_amounts(test_text1)
    print("Test 1:", result1)
    
    # Test 2 - Fallback heurystyczny  
    test_text2 = """
    Materiały budowlane 123.45 zł
    Transport 67.89 zł
    Większa kwota końcowa: 19407.97 zł
    """
    
    result2 = extract_summary_amounts(test_text2)
    print("Test 2:", result2)
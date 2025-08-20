#!/usr/bin/env python3
"""
🔧 SERENA Enhancement: Improved brutto amount extraction
Finds the highest amount as brutto when standard patterns fail
"""

import re
import logging
from typing import Optional, List, Dict, Tuple

logger = logging.getLogger(__name__)

def parse_amount(text: str) -> float:
    """Parse amount from text string"""
    try:
        # Remove all non-numeric except comma and dot
        cleaned = re.sub(r'[^\d,.]', '', text)
        # Replace comma with dot for float conversion
        cleaned = cleaned.replace(',', '.')
        # Remove extra dots (thousand separators)
        parts = cleaned.split('.')
        if len(parts) > 2:
            # Keep only last dot as decimal separator
            cleaned = ''.join(parts[:-1]) + '.' + parts[-1]
        return float(cleaned)
    except:
        return 0.0

def find_brutto_enhanced(text: str) -> Dict[str, any]:
    """
    🔧 SERENA: Enhanced brutto detection with multiple strategies
    
    Returns:
        {
            'brutto': float,
            'confidence': float (0-1),
            'method': str (how it was found),
            'context': str (surrounding text)
        }
    """
    
    result = {
        'brutto': 0.0,
        'confidence': 0.0,
        'method': 'not_found',
        'context': ''
    }
    
    text_upper = text.upper()
    text_lower = text.lower()
    
    # Strategy 1: Standard keywords (high confidence)
    brutto_keywords = [
        (r'BRUTTO[\s:]*([0-9\s,.]+)', 0.95, 'keyword_brutto'),
        (r'DO\s+ZAPŁATY[\s:]*([0-9\s,.]+)', 0.95, 'keyword_do_zaplaty'),
        (r'RAZEM[\s:]*([0-9\s,.]+)', 0.9, 'keyword_razem'),
        (r'SUMA[\s:]*([0-9\s,.]+)', 0.9, 'keyword_suma'),
        (r'TOTAL[\s:]*([0-9\s,.]+)', 0.9, 'keyword_total'),
        (r'ŁĄCZNIE[\s:]*([0-9\s,.]+)', 0.85, 'keyword_lacznie'),
        (r'OGÓŁEM[\s:]*([0-9\s,.]+)', 0.85, 'keyword_ogolem'),
        (r'CAŁKOWITA[\s:]*([0-9\s,.]+)', 0.85, 'keyword_calkowita'),
        (r'WARTOŚĆ\s+BRUTTO[\s:]*([0-9\s,.]+)', 0.95, 'keyword_wartosc_brutto'),
        (r'KWOTA\s+BRUTTO[\s:]*([0-9\s,.]+)', 0.95, 'keyword_kwota_brutto'),
        (r'KWOTA\s+DO\s+ZAPŁATY[\s:]*([0-9\s,.]+)', 0.95, 'keyword_kwota_do_zaplaty'),
    ]
    
    for pattern, confidence, method in brutto_keywords:
        match = re.search(pattern, text_upper)
        if match:
            amount = parse_amount(match.group(1))
            if amount > 0 and amount > result['brutto']:
                result['brutto'] = amount
                result['confidence'] = confidence
                result['method'] = method
                # Get context (50 chars before and after)
                start = max(0, match.start() - 50)
                end = min(len(text), match.end() + 50)
                result['context'] = text[start:end].strip()
                logger.info(f"✅ Found brutto with {method}: {amount} (confidence: {confidence})")
    
    # If found with high confidence, return
    if result['confidence'] >= 0.85:
        return result
    
    # Strategy 2: Find all amounts and pick the highest (medium confidence)
    all_amounts = find_all_amounts(text)
    
    if all_amounts:
        # Filter reasonable amounts (not too small, not too large)
        reasonable_amounts = [a for a in all_amounts if 10.0 <= a <= 999999.99]
        
        if reasonable_amounts:
            highest = max(reasonable_amounts)
            
            # Check if it's in the bottom part of document (footer)
            highest_str = format_amount_variants(highest)
            for variant in highest_str:
                pos = text_lower.rfind(variant.lower())
                if pos > 0:
                    # Check if in bottom 30% of document
                    if pos > len(text) * 0.7:
                        confidence = 0.75
                        method = 'highest_in_footer'
                    else:
                        confidence = 0.6
                        method = 'highest_amount'
                    
                    # Only update if better than current
                    if confidence > result['confidence']:
                        result['brutto'] = highest
                        result['confidence'] = confidence
                        result['method'] = method
                        # Get context
                        start = max(0, pos - 50)
                        end = min(len(text), pos + len(variant) + 50)
                        result['context'] = text[start:end].strip()
                        logger.info(f"✅ Found brutto as {method}: {highest} (confidence: {confidence})")
                    break
    
    # Strategy 3: Look for amount patterns in specific sections
    if result['confidence'] < 0.7:
        # Look for table-like structures with amounts
        table_patterns = [
            r'NETTO\s+VAT\s+BRUTTO\s*\n[^\n]*?([0-9\s,.]+)\s*$',  # Last amount in row
            r'([0-9\s,.]+)\s+([0-9\s,.]+)\s+([0-9\s,.]+)',  # Three amounts in row
        ]
        
        for pattern in table_patterns:
            matches = re.finditer(pattern, text, re.MULTILINE)
            for match in matches:
                # Get the last group (should be brutto)
                amount_text = match.group(match.lastindex) if match.lastindex else match.group(0)
                amount = parse_amount(amount_text)
                
                if amount > 0 and amount > result['brutto']:
                    result['brutto'] = amount
                    result['confidence'] = 0.7
                    result['method'] = 'table_structure'
                    start = max(0, match.start() - 30)
                    end = min(len(text), match.end() + 30)
                    result['context'] = text[start:end].strip()
                    logger.info(f"✅ Found brutto in table: {amount}")
    
    # Strategy 4: Currency context (PLN, zł, EUR, etc.)
    if result['confidence'] < 0.6:
        currency_patterns = [
            r'([0-9\s,.]+)\s*(?:PLN|ZŁ|ZL|ZŁOTYCH)',
            r'([0-9\s,.]+)\s*(?:EUR|EURO)',
            r'([0-9\s,.]+)\s*(?:USD|DOLARÓW)',
        ]
        
        amounts_with_currency = []
        for pattern in currency_patterns:
            matches = re.finditer(pattern, text_upper)
            for match in matches:
                amount = parse_amount(match.group(1))
                if 10.0 <= amount <= 999999.99:
                    amounts_with_currency.append(amount)
        
        if amounts_with_currency:
            highest = max(amounts_with_currency)
            if highest > result['brutto']:
                result['brutto'] = highest
                result['confidence'] = 0.5
                result['method'] = 'currency_context_highest'
                logger.info(f"✅ Found brutto from currency context: {highest}")
    
    return result

def find_all_amounts(text: str) -> List[float]:
    """Find all amounts in text"""
    amounts = []
    
    # Multiple patterns to catch different formats
    patterns = [
        r'\b(\d{1,3}(?:\s\d{3})*(?:[,.]\d{2})?)\b',  # With spaces as thousands
        r'\b(\d{1,3}(?:\.\d{3})*(?:,\d{2})?)\b',      # Dots as thousands, comma decimal
        r'\b(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\b',      # Comma as thousands, dot decimal
        r'\b(\d+[,.]\d{2})\b',                         # Simple decimal
        r'\b(\d{3,})\b',                                # Large numbers without decimals
    ]
    
    seen = set()
    for pattern in patterns:
        matches = re.finditer(pattern, text)
        for match in matches:
            amount = parse_amount(match.group(1))
            if amount > 0 and amount not in seen:
                amounts.append(amount)
                seen.add(amount)
    
    return sorted(amounts)

def format_amount_variants(amount: float) -> List[str]:
    """Generate different string representations of amount"""
    variants = []
    
    # With 2 decimals
    variants.append(f"{amount:.2f}")
    variants.append(f"{amount:.2f}".replace('.', ','))
    
    # With space thousands separator
    if amount >= 1000:
        formatted = f"{amount:,.2f}"
        variants.append(formatted)
        variants.append(formatted.replace(',', ' '))
        variants.append(formatted.replace(',', '.').replace('.', ',', 1))
    
    # Without decimals if whole number
    if amount == int(amount):
        variants.append(str(int(amount)))
    
    return variants

def extract_amounts_with_context(text: str) -> List[Dict]:
    """
    Extract all amounts with their surrounding context
    Useful for debugging and understanding document structure
    """
    results = []
    
    # Find all amounts with context
    pattern = r'(.{0,30})(\d{1,3}(?:[\s,.]\d{3})*(?:[,.]\d{2})?)(.{0,30})'
    
    matches = re.finditer(pattern, text)
    for match in matches:
        amount = parse_amount(match.group(2))
        if amount > 0:
            results.append({
                'amount': amount,
                'before': match.group(1).strip(),
                'after': match.group(3).strip(),
                'full_context': match.group(0).strip()
            })
    
    # Sort by amount descending
    results.sort(key=lambda x: x['amount'], reverse=True)
    
    return results

# Integration function for universal_parser.py
def enhance_brutto_extraction(text: str, existing_result: Dict = None) -> float:
    """
    Integration point for universal_parser.py
    Call this when standard brutto extraction fails or returns 0
    """
    
    # If existing result has brutto, validate it
    if existing_result and existing_result.get('brutto', 0) > 0:
        return existing_result['brutto']
    
    # Try enhanced extraction
    enhanced = find_brutto_enhanced(text)
    
    if enhanced['confidence'] >= 0.5:
        logger.info(f"🔧 SERENA: Enhanced brutto extraction successful: {enhanced['brutto']} "
                   f"(method: {enhanced['method']}, confidence: {enhanced['confidence']})")
        return enhanced['brutto']
    
    # Last resort - return highest amount if reasonable
    all_amounts = find_all_amounts(text)
    if all_amounts:
        highest = max(all_amounts)
        if 10.0 <= highest <= 999999.99:
            logger.warning(f"⚠️ SERENA: Using highest amount as brutto (low confidence): {highest}")
            return highest
    
    return 0.0

if __name__ == "__main__":
    # Test with sample text
    test_text = """
    FAKTURA VAT NR 123/2025
    
    Sprzedawca: Test Company
    NIP: 123-456-78-90
    
    Nabywca: Another Company
    NIP: 987-654-32-10
    
    Pozycje:
    1. Usługa IT - 1000.00 zł
    
    Podsumowanie:
    Netto: 1000.00
    VAT 23%: 230.00
    RAZEM: 1230.00 PLN
    
    Do zapłaty: 1230.00 zł
    """
    
    result = find_brutto_enhanced(test_text)
    print(f"Found brutto: {result['brutto']} (confidence: {result['confidence']}, method: {result['method']})")
    print(f"Context: {result['context'][:100]}...")
#!/usr/bin/env python3
"""
Invoice Page Merger - Inteligentne łączenie stron tej samej faktury
Rozwiązuje problem dwustronnych faktur traktowanych jako osobne dokumenty
"""

import re
import logging
import os
from typing import List, Dict, Optional, Tuple
import PyPDF2
from io import BytesIO

logger = logging.getLogger(__name__)

def extract_basic_invoice_info(text: str) -> Dict[str, str]:
    """
    Wyciąga podstawowe informacje z tekstu strony do grupowania
    """
    info = {
        'invoice_number': None,
        'issue_date': None,
        'company_name': None,
        'page_info': None,
        'has_financial_data': False
    }
    
    # Wzorce do wyciągania informacji
    patterns = {
        'invoice_number': [
            r'FAKTURA\s+(?:VAT\s+)?NR[:.]?\s*([A-Z0-9\/\-\.]+)',
            r'NR[:.]?\s*([A-Z0-9\/\-\.]+)',
            r'INVOICE\s+(?:NO[:.]?\s*)?([A-Z0-9\/\-\.]+)',
            r'(\d{10,})',  # Długie numery jak 1120054017 (simplified)
        ],
        'issue_date': [
            r'data\s+wystawienia[:.]?\s*(\d{1,2}\s*[\/\-\.]\s*\d{1,2}\s*[\/\-\.]\s*\d{2,4})',
            r'wystawiona\s+dnia[:.]?\s*(\d{1,2}\s*[\/\-\.]\s*\d{1,2}\s*[\/\-\.]\s*\d{2,4})',
            r'issue\s+date[:.]?\s*(\d{1,2}\s*[\/\-\.]\s*\d{1,2}\s*[\/\-\.]\s*\d{2,4})',
            r'(\d{1,2}\s*[\/\-\.]\s*\d{1,2}\s*[\/\-\.]\s*\d{2,4})',  # Ogólny pattern z spacjami
        ],
        'company_name': [
            r'NABYWCA[:.]?\s*([A-Z\s\.]+?)(?:\n|ADRES[:.]|NIP[:.]|$)',
            r'BUYER[:.]?\s*([A-Z\s\.]+?)(?:\n|ADDRESS[:.]|TAX[:.]|$)',
            r'KLIENT[:.]?\s*([A-Z\s\.]+?)(?:\n|ADRES[:.]|NIP[:.]|$)',
        ],
        'page_info': [
            r'Strona\s*(\d+)\s*[/\\]\s*(\d+)',
            r'Page\s*(\d+)\s*[/\\]\s*(\d+)',
            r'(\d+)\s*/\s*(\d+)\s*$'  # Na końcu linii
        ]
    }
    
    text_upper = text.upper()
    
    # Wyciągnij każdą informację
    for field, field_patterns in patterns.items():
        for pattern in field_patterns:
            match = re.search(pattern, text_upper)
            if match:
                if field == 'page_info':
                    info[field] = f"{match.group(1)}/{match.group(2)}"
                else:
                    value = match.group(1).strip()
                    # Clean invoice number - remove trailing garbage
                    if field == 'invoice_number':
                        # Extract just the numeric part if it's mixed
                        clean_match = re.search(r'(\d{10,})', value)
                        if clean_match:
                            value = clean_match.group(1)
                    # Clean issue date - remove spaces
                    elif field == 'issue_date':
                        value = re.sub(r'\s+', '', value)  # Remove all spaces
                    info[field] = value
                break
    
    # Sprawdź czy strona ma dane finansowe (kwoty, VAT, pozycje)
    financial_indicators = [
        r'WARTOŚĆ\s+NETTO', r'WARTOŚĆ\s+BRUTTO', r'KWOTA\s+VAT',
        r'\d+[,\.]\d{2}\s*PLN', r'VAT\s*\d+%', r'RAZEM\s+NETTO',
        r'SUMA', r'RAZEM', r'TOTAL', r'LP\s+JM\s+ILOŚĆ'
    ]
    
    for indicator in financial_indicators:
        if re.search(indicator, text_upper):
            info['has_financial_data'] = True
            break
    
    logger.info(f"📋 Extracted info: invoice={info['invoice_number']}, date={info['issue_date']}, "
               f"company={info['company_name'][:30] if info['company_name'] else 'None'}, "
               f"page={info['page_info']}, financial={info['has_financial_data']}")
    
    return info

def extract_pages_from_pdf(pdf_file) -> List[Dict]:
    """
    Wyciąga tekst z każdej strony PDF osobno
    """
    pages = []
    
    try:
        pdf_file.seek(0)
        pdf_reader = PyPDF2.PdfReader(pdf_file)
        
        logger.info(f"📄 PDF has {len(pdf_reader.pages)} pages")
        
        for page_num, page in enumerate(pdf_reader.pages, 1):
            try:
                page_text = page.extract_text()
                
                if len(page_text.strip()) < 50:  # Za mało tekstu
                    logger.warning(f"⚠️ Page {page_num} has too little text ({len(page_text)} chars)")
                    continue
                
                page_info = extract_basic_invoice_info(page_text)
                page_info['page_number'] = page_num
                page_info['text'] = page_text
                page_info['text_length'] = len(page_text)
                
                pages.append(page_info)
                
                logger.info(f"✅ Page {page_num}: {len(page_text)} chars, "
                           f"invoice={page_info['invoice_number']}, "
                           f"financial={page_info['has_financial_data']}")
                
                # Debug output only in test mode
                if __name__ == "__main__":
                    print(f"PAGE {page_num} (first 200 chars): {page_text[:200]}")
                    print(f"  -> invoice_number: {page_info['invoice_number']}")
                    print(f"  -> issue_date: {page_info['issue_date']}")
                    print(f"  -> company_name: {page_info['company_name']}")
                    print(f"  -> page_info: {page_info['page_info']}")
                    print(f"  -> has_financial_data: {page_info['has_financial_data']}\n")
                
            except Exception as e:
                logger.error(f"❌ Error extracting page {page_num}: {e}")
                continue
        
        return pages
        
    except Exception as e:
        logger.error(f"❌ Error reading PDF: {e}")
        return []

def group_related_pages(pages: List[Dict]) -> List[List[Dict]]:
    """
    Grupuje strony należące do tej samej faktury
    """
    if len(pages) <= 1:
        return [pages] if pages else []
    
    groups = {}
    
    for page in pages:
        # Utwórz klucz grupowania na podstawie numeru faktury + daty
        invoice_num = page['invoice_number']
        issue_date = page['issue_date']
        
        if not invoice_num:
            # Jeśli brak numeru faktury, traktuj jako osobną grupę
            group_key = f"page_{page['page_number']}"
        else:
            # Klucz: numer faktury + data (jeśli jest)
            group_key = invoice_num
            if issue_date:
                group_key += f"_{issue_date}"
        
        if group_key not in groups:
            groups[group_key] = []
        
        groups[group_key].append(page)
    
    result = list(groups.values())
    
    logger.info(f"📊 Grouped {len(pages)} pages into {len(result)} groups:")
    for i, group in enumerate(result, 1):
        pages_info = [f"p{p['page_number']}" for p in group]
        invoice_nums = set(p['invoice_number'] for p in group if p['invoice_number'])
        logger.info(f"  Group {i}: {pages_info} - invoices: {invoice_nums}")
    
    return result

def select_primary_page(group: List[Dict]) -> Dict:
    """
    Wybiera główną stronę z grupy (z danymi finansowymi)
    """
    if len(group) == 1:
        return group[0]
    
    # Preferuj strony z danymi finansowymi
    financial_pages = [p for p in group if p['has_financial_data']]
    if financial_pages:
        # Z finansowych wybierz najdłuższą
        primary = max(financial_pages, key=lambda p: p['text_length'])
        logger.info(f"📋 Selected primary page {primary['page_number']} (financial data, {primary['text_length']} chars)")
        return primary
    
    # Jeśli żadna nie ma danych finansowych, wybierz najdłuższą
    primary = max(group, key=lambda p: p['text_length'])
    logger.info(f"📋 Selected primary page {primary['page_number']} (longest, {primary['text_length']} chars)")
    return primary

def create_merged_context(group: List[Dict]) -> str:
    """
    Tworzy połączony kontekst dla AI z wszystkich stron grupy
    """
    if len(group) == 1:
        return group[0]['text']
    
    primary = select_primary_page(group)
    context = f"=== DOKUMENT WIELOSTRONICOWY - STRONA GŁÓWNA (STRONA {primary['page_number']}) ===\n"
    context += primary['text']
    context += "\n\n"
    
    # Dodaj pozostałe strony jako kontekst dodatkowy
    for page in group:
        if page['page_number'] != primary['page_number']:
            context += f"=== STRONA DODATKOWA (STRONA {page['page_number']}) ===\n"
            context += page['text']
            context += "\n\n"
    
    logger.info(f"🔗 Merged {len(group)} pages into single context ({len(context)} chars)")
    return context

def process_multipage_invoice(pdf_file) -> Tuple[bool, List[str], Optional[str]]:
    """
    Główna funkcja - analizuje PDF i zwraca zmergowane konteksty
    
    Returns:
        (is_multipage, merged_contexts, error_message)
        - is_multipage: czy wykryto multi-page dokument
        - merged_contexts: lista tekstów do przetwarzania przez AI
        - error_message: opis błędu jeśli wystąpił
    """
    try:
        # Wyciągnij strony
        pages = extract_pages_from_pdf(pdf_file)
        
        if not pages:
            return False, [], "Nie udało się wyciągnąć tekstu ze stron PDF"
        
        if len(pages) == 1:
            # Pojedyncza strona - zwróć oryginalny tekst
            return False, [pages[0]['text']], None
        
        # Pogrupuj strony
        groups = group_related_pages(pages)
        
        # Utwórz konteksty dla każdej grupy
        merged_contexts = []
        for group in groups:
            merged_context = create_merged_context(group)
            merged_contexts.append(merged_context)
        
        is_multipage = any(len(group) > 1 for group in groups)
        
        if is_multipage:
            logger.info(f"✅ Multipage invoice detected: {len(groups)} document(s) with merged pages")
        else:
            logger.info(f"📄 Multiple separate documents detected: {len(groups)} individual documents")
        
        return is_multipage, merged_contexts, None
        
    except Exception as e:
        logger.error(f"❌ Error processing multipage invoice: {e}")
        return False, [], f"Błąd przetwarzania: {str(e)}"

# ===== FUNKCJE POMOCNICZE DLA TESTOWANIA =====

def test_multipage_detection(pdf_path: str):
    """Funkcja testowa do debugowania"""
    try:
        with open(pdf_path, 'rb') as f:
            is_multipage, contexts, error = process_multipage_invoice(f)
            
            print(f"\n🧪 TEST RESULTS for {pdf_path}")
            print(f"Is multipage: {is_multipage}")
            print(f"Number of contexts: {len(contexts)}")
            print(f"Error: {error}")
            
            for i, context in enumerate(contexts, 1):
                print(f"\n📄 Context {i} ({len(context)} chars):")
                print(context[:200] + "..." if len(context) > 200 else context)
                
    except Exception as e:
        print(f"❌ Test error: {e}")

if __name__ == "__main__":
    # Test z przykładowym plikiem
    test_file = "/Users/mafinus/Downloads/FS_1120054017_Krakow.pdf"
    if os.path.exists(test_file):
        test_multipage_detection(test_file)
    else:
        print("Test file not found")
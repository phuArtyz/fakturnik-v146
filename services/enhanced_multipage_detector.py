#!/usr/bin/env python3
"""
🚀 SERENA: Enhanced Multipage Detector
Inteligentne rozpoznawanie: jedna faktura na wielu stronach vs wiele faktur

Problem: Obecny system nie zawsze poprawnie określa czy PDF zawiera:
1. JEDNĄ fakturę na wielu stronach (np. 2-stronicowa szczegółowa faktura)  
2. WIELE oddzielnych faktur (np. 3 różne faktury w jednym pliku)

Rozwiązanie: Machine learning-like approach z wieloma kryteriami
"""

import re
import logging
import PyPDF2
from typing import List, Dict, Tuple, Optional
from datetime import datetime
import hashlib

logger = logging.getLogger(__name__)

class EnhancedMultipageDetector:
    """
    Zaawansowany detektor dokumentów wielostronicowych
    """
    
    def __init__(self):
        # Patterns for invoice identification
        self.invoice_patterns = [
            r'FAKTURA\s+(?:VAT\s+)?(?:NR[:.]?\s*)?([A-Z0-9\/\-\.]+)',
            r'INVOICE\s+(?:NO[:.]?\s*)?([A-Z0-9\/\-\.]+)',
            r'F(?:V|A)?[\s\/]*(\d{1,4}\/\d{1,4}\/\d{2,4})',  # F 123/456/2024
            r'(\d{10,15})',  # Long numeric IDs
        ]
        
        self.date_patterns = [
            r'(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
            r'(\d{2,4}[\/\-\.]\d{1,2}[\/\-\.]\d{1,2})',
        ]
        
        self.amount_patterns = [
            r'(\d{1,3}(?:[\s,]\d{3})*[,\.]\d{2})\s*(?:PLN|zł|EUR|USD)',
            r'(?:RAZEM|SUMA|TOTAL|BRUTTO)[\s:]*(\d{1,3}(?:[\s,]\d{3})*[,\.]\d{2})',
        ]
        
        # Financial section indicators
        self.financial_indicators = [
            'RAZEM', 'SUMA', 'TOTAL', 'WARTOŚĆ NETTO', 'WARTOŚĆ BRUTTO',
            'KWOTA VAT', 'DO ZAPŁATY', 'AMOUNT DUE', 'VAT AMOUNT'
        ]
        
        # Continuation indicators (signs of multi-page invoice)
        self.continuation_indicators = [
            'cd.', 'ciąg dalszy', 'continued', 'strona', 'page',
            'przeniesienie', 'carry forward', 'razem przeniesienie'
        ]
    
    def analyze_pdf_structure(self, pdf_file) -> Dict:
        """
        Analizuje strukturę PDF i zwraca szczegółowe informacje
        
        Returns:
            {
                'total_pages': int,
                'pages': [page_analysis_dict],
                'decision': 'single_multipage' | 'multiple_documents',
                'confidence': 0.0-1.0,
                'reasoning': [list_of_reasons]
            }
        """
        try:
            pdf_file.seek(0)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            total_pages = len(pdf_reader.pages)
            
            if total_pages == 1:
                return {
                    'total_pages': 1,
                    'pages': [self._analyze_page(pdf_reader.pages[0], 1, total_pages)],
                    'decision': 'single_document',
                    'confidence': 1.0,
                    'reasoning': ['Single page document']
                }
            
            # Analyze each page
            pages_analysis = []
            for i, page in enumerate(pdf_reader.pages):
                page_analysis = self._analyze_page(page, i + 1, total_pages)
                pages_analysis.append(page_analysis)
            
            # Make decision based on analysis
            decision_result = self._make_decision(pages_analysis)
            
            return {
                'total_pages': total_pages,
                'pages': pages_analysis,
                'decision': decision_result['decision'],
                'confidence': decision_result['confidence'],
                'reasoning': decision_result['reasoning']
            }
            
        except Exception as e:
            logger.error(f"❌ Error analyzing PDF structure: {e}")
            return {
                'total_pages': 0,
                'pages': [],
                'decision': 'error',
                'confidence': 0.0,
                'reasoning': [f'Analysis error: {str(e)}']
            }
    
    def _analyze_page(self, page, page_num: int, total_pages: int) -> Dict:
        """
        Analizuje pojedynczą stronę PDF
        """
        try:
            text = page.extract_text()
            text_upper = text.upper()
            
            analysis = {
                'page_number': page_num,
                'text_length': len(text),
                'text_preview': text[:200],
                'invoice_numbers': [],
                'dates': [],
                'amounts': [],
                'has_header': False,
                'has_financial_section': False,
                'has_continuation_indicators': False,
                'company_names': [],
                'invoice_score': 0.0,  # How much this looks like start of invoice
                'continuation_score': 0.0,  # How much this looks like continuation
                'financial_score': 0.0  # How much financial data is here
            }
            
            # Extract invoice numbers
            for pattern in self.invoice_patterns:
                matches = re.findall(pattern, text_upper)
                analysis['invoice_numbers'].extend(matches)
            
            # Extract dates
            for pattern in self.date_patterns:
                matches = re.findall(pattern, text)
                analysis['dates'].extend(matches)
            
            # Extract amounts
            for pattern in self.amount_patterns:
                matches = re.findall(pattern, text_upper)
                analysis['amounts'].extend(matches)
            
            # Check for header indicators
            header_patterns = ['FAKTURA', 'INVOICE', 'NABYWCA', 'BUYER', 'SPRZEDAWCA', 'SELLER']
            analysis['has_header'] = any(pattern in text_upper for pattern in header_patterns)
            
            # Check for financial section
            analysis['has_financial_section'] = any(indicator in text_upper for indicator in self.financial_indicators)
            
            # Check for continuation indicators
            analysis['has_continuation_indicators'] = any(indicator in text_upper for indicator in self.continuation_indicators)
            
            # Calculate scores
            analysis['invoice_score'] = self._calculate_invoice_score(analysis, text_upper)
            analysis['continuation_score'] = self._calculate_continuation_score(analysis, text_upper)
            analysis['financial_score'] = self._calculate_financial_score(analysis, text_upper)
            
            logger.info(f"📄 Page {page_num}: invoice_score={analysis['invoice_score']:.2f}, "
                       f"continuation_score={analysis['continuation_score']:.2f}, "
                       f"financial_score={analysis['financial_score']:.2f}")
            
            return analysis
            
        except Exception as e:
            logger.error(f"❌ Error analyzing page {page_num}: {e}")
            return {
                'page_number': page_num,
                'text_length': 0,
                'error': str(e),
                'invoice_score': 0.0,
                'continuation_score': 0.0,
                'financial_score': 0.0
            }
    
    def _calculate_invoice_score(self, analysis: Dict, text_upper: str) -> float:
        """
        Oblicza prawdopodobieństwo że strona to początek faktury
        """
        score = 0.0
        
        # Invoice numbers found
        if analysis['invoice_numbers']:
            score += 0.4
        
        # Has header elements
        if analysis['has_header']:
            score += 0.3
        
        # Has dates (issue date)
        if analysis['dates']:
            score += 0.2
        
        # Found buyer/seller info
        if any(word in text_upper for word in ['NABYWCA', 'BUYER', 'SPRZEDAWCA', 'SELLER']):
            score += 0.1
        
        return min(score, 1.0)
    
    def _calculate_continuation_score(self, analysis: Dict, text_upper: str) -> float:
        """
        Oblicza prawdopodobieństwo że strona to kontynuacja dokumentu
        """
        score = 0.0
        
        # Explicit continuation indicators
        if analysis['has_continuation_indicators']:
            score += 0.4
        
        # No invoice header but has content
        if not analysis['has_header'] and analysis['text_length'] > 100:
            score += 0.2
        
        # Has financial data but no invoice number (continuation of itemized list)
        if analysis['has_financial_section'] and not analysis['invoice_numbers']:
            score += 0.3
        
        # Page numbering in header/footer
        if re.search(r'(?:STRONA|PAGE)\s*\d+', text_upper):
            score += 0.1
        
        return min(score, 1.0)
    
    def _calculate_financial_score(self, analysis: Dict, text_upper: str) -> float:
        """
        Oblicza ile danych finansowych jest na stronie
        """
        score = 0.0
        
        # Found amounts
        if analysis['amounts']:
            score += min(len(analysis['amounts']) * 0.1, 0.4)
        
        # Has financial section
        if analysis['has_financial_section']:
            score += 0.3
        
        # VAT information
        if 'VAT' in text_upper:
            score += 0.2
        
        # Summary section
        if any(word in text_upper for word in ['RAZEM', 'SUMA', 'TOTAL']):
            score += 0.1
        
        return min(score, 1.0)
    
    def _make_decision(self, pages_analysis: List[Dict]) -> Dict:
        """
        Podejmuje decyzję na podstawie analizy wszystkich stron
        """
        total_pages = len(pages_analysis)
        
        if total_pages <= 1:
            return {
                'decision': 'single_document',
                'confidence': 1.0,
                'reasoning': ['Single page document']
            }
        
        # Count pages with high invoice scores (potential invoice starts)
        high_invoice_pages = [p for p in pages_analysis if p['invoice_score'] > 0.6]
        medium_invoice_pages = [p for p in pages_analysis if 0.3 < p['invoice_score'] <= 0.6]
        
        # Count continuation pages
        continuation_pages = [p for p in pages_analysis if p['continuation_score'] > 0.4]
        
        reasoning = []
        
        # Decision logic
        if len(high_invoice_pages) > 1:
            # Multiple pages with strong invoice indicators
            reasoning.append(f"Found {len(high_invoice_pages)} pages with strong invoice headers")
            reasoning.append("Multiple separate invoices detected")
            return {
                'decision': 'multiple_documents',
                'confidence': 0.8 + min(len(high_invoice_pages) * 0.1, 0.2),
                'reasoning': reasoning
            }
        
        elif len(high_invoice_pages) == 1 and len(continuation_pages) > 0:
            # One strong invoice start + continuation pages
            reasoning.append("One clear invoice header with continuation pages")
            reasoning.append("Single multi-page invoice detected")
            return {
                'decision': 'single_multipage',
                'confidence': 0.7 + min(len(continuation_pages) * 0.1, 0.3),
                'reasoning': reasoning
            }
        
        elif len(high_invoice_pages) == 1 and total_pages <= 3:
            # One invoice header, short document
            reasoning.append("Single invoice header in short document")
            return {
                'decision': 'single_multipage',
                'confidence': 0.6,
                'reasoning': reasoning
            }
        
        elif len(medium_invoice_pages) > 1:
            # Multiple pages with medium invoice indicators
            reasoning.append(f"Found {len(medium_invoice_pages)} pages with invoice-like content")
            reasoning.append("Likely multiple documents")
            return {
                'decision': 'multiple_documents',
                'confidence': 0.6,
                'reasoning': reasoning
            }
        
        else:
            # Fallback: analyze by unique invoice numbers
            all_invoice_numbers = []
            for page in pages_analysis:
                all_invoice_numbers.extend(page.get('invoice_numbers', []))
            
            unique_numbers = set(all_invoice_numbers)
            
            if len(unique_numbers) > 1:
                reasoning.append(f"Found {len(unique_numbers)} unique invoice numbers")
                return {
                    'decision': 'multiple_documents',
                    'confidence': 0.5 + min(len(unique_numbers) * 0.1, 0.3),
                    'reasoning': reasoning
                }
            else:
                reasoning.append("Unclear structure, defaulting to single document")
                return {
                    'decision': 'single_multipage',
                    'confidence': 0.4,
                    'reasoning': reasoning
                }
    
    def process_with_decision(self, pdf_file) -> Tuple[str, List[str], Dict]:
        """
        Główna funkcja - analizuje i zwraca wynik
        
        Returns:
            (decision, contexts, analysis_info)
            decision: 'single_multipage' | 'multiple_documents' | 'error'
            contexts: Lista tekstów do przetwarzania
            analysis_info: Szczegółowe informacje o analizie
        """
        try:
            analysis_result = self.analyze_pdf_structure(pdf_file)
            
            if analysis_result['decision'] == 'error':
                return 'error', [], analysis_result
            
            # Generate contexts based on decision
            if analysis_result['decision'] in ['single_document', 'single_multipage']:
                # Merge all pages into one context
                merged_text = ""
                for page in analysis_result['pages']:
                    if 'text_preview' in page:
                        # Get full text (not just preview)
                        pdf_file.seek(0)
                        pdf_reader = PyPDF2.PdfReader(pdf_file)
                        page_text = pdf_reader.pages[page['page_number'] - 1].extract_text()
                        merged_text += f"\n\n=== STRONA {page['page_number']} ===\n\n" + page_text
                
                contexts = [merged_text.strip()]
                
            else:  # multiple_documents
                # Create separate context for each page with high invoice score
                contexts = []
                pdf_file.seek(0)
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                
                for page in analysis_result['pages']:
                    if page['invoice_score'] > 0.3:  # Threshold for separate document
                        page_text = pdf_reader.pages[page['page_number'] - 1].extract_text()
                        contexts.append(page_text)
            
            logger.info(f"✅ Enhanced detection: {analysis_result['decision']} with {len(contexts)} contexts "
                       f"(confidence: {analysis_result['confidence']:.2f})")
            
            return analysis_result['decision'], contexts, analysis_result
            
        except Exception as e:
            logger.error(f"❌ Error in enhanced multipage detection: {e}")
            return 'error', [], {'error': str(e)}


# Integration function for existing system
def enhanced_multipage_analysis(pdf_file) -> Tuple[bool, List[str], Optional[str]]:
    """
    Funkcja kompatybilna z istniejącym systemem
    
    Returns:
        (is_multipage, contexts, error_message)
        - is_multipage: czy wykryto wielostronicowy dokument lub wiele dokumentów
        - contexts: lista kontekstów do przetwarzania
        - error_message: błąd jeśli wystąpił
    """
    try:
        detector = EnhancedMultipageDetector()
        decision, contexts, analysis_info = detector.process_with_decision(pdf_file)
        
        if decision == 'error':
            return False, [], analysis_info.get('error', 'Unknown error')
        
        # Map decisions to existing boolean system
        is_multipage = decision in ['single_multipage', 'multiple_documents']
        
        if not contexts:
            return False, [], "No contexts generated"
        
        return is_multipage, contexts, None
        
    except Exception as e:
        logger.error(f"❌ Error in enhanced multipage analysis: {e}")
        return False, [], f"Analysis error: {str(e)}"
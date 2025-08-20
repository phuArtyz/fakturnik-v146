#!/usr/bin/env python3
"""
AI Service - Extracted from DropzoneManager  
Handles AI analysis and data extraction from invoice text
"""

import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

# 🚀 SERENA FIX: Import detect_paragon dla inbox workflow
try:
    from processors.invoice_processor import detect_paragon
except ImportError as e:
    logger.error(f"Could not import detect_paragon: {e}")
    def detect_paragon(text):
        return False  # Fallback function


class AIService:
    """
    Dedicated service for AI analysis of invoice text
    Handles OpenAI GPT analysis and data extraction
    """
    
    def __init__(self):
        """Initialize AI service"""
        self.model = "gpt-4"
        self.confidence_threshold = 0.6
        
    def analyze_invoice_text(self, text: str, ocr_data: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """
        Analyze invoice text using AI to extract structured data
        Enhanced with Sequential Document Classification
        
        Args:
            text: Raw text extracted from invoice
            ocr_data: Optional OCR data structure for enhanced classification
            
        Returns:
            Dictionary with extracted invoice data or None if analysis failed
        """
        try:
            # 🧠 PHASE 1 v1.46: Sequential Document Classification
            classification_result = None
            try:
                from services.sequential_document_classifier import get_sequential_document_classifier
                classifier = get_sequential_document_classifier()
                
                # Prepare OCR data for classification
                ocr_data = ocr_data or {}
                classification_result = classifier.sequential_classify_document(text, ocr_data)
                
                logger.info(f"🧠 Sequential classification: {classification_result.document_type} (confidence: {classification_result.confidence:.2f})")
                
            except Exception as e:
                logger.warning(f"Sequential classification failed, using legacy detection: {e}")
                
            # 🚀 SERENA FIX: Sprawdź typ dokumentu PRZED analizą OpenAI
            is_paragon = detect_paragon(text)
            logger.info(f"🚀 SERENA: Inbox workflow - detect_paragon result: {is_paragon}")
            
            # Use existing OpenAI service
            from services.openai_service import analyze_invoice_with_ai
            
            ai_result = analyze_invoice_with_ai(text)
            
            if ai_result:
                # 🧠 PHASE 1 v1.46: Apply Sequential Document Classification Results
                if classification_result and classification_result.confidence > 0.6:
                    # Apply auto-settings from Sequential Thinking classification
                    auto_settings = classification_result.auto_settings
                    
                    # Apply document type
                    if classification_result.document_type == 'paragon':
                        ai_result['typ'] = auto_settings.get('typ', 'Faktura uproszczona')
                        ai_result['is_paragon'] = True
                        ai_result['status_platnosci'] = auto_settings.get('status_platnosci', 'oplacony')
                        ai_result['kategoria'] = auto_settings.get('auto_kategoria', ai_result.get('kategoria', 'Koszty centrala'))
                        ai_result['lokal'] = auto_settings.get('auto_lokal', ai_result.get('lokal', 'CENTRALA'))
                        ai_result['termin_platnosci'] = ''  # Hide for paragons
                        ai_result['numer_konta'] = ai_result.get('numer_konta', '')  # Hide for paragons
                        logger.info(f"✅ Sequential: Paragon auto-configured (confidence: {classification_result.confidence:.2f})")
                        
                    elif classification_result.document_type == 'zaliczka':
                        ai_result['typ'] = auto_settings.get('typ', 'Zaliczka')
                        ai_result['is_advance_payment'] = True
                        ai_result['status_platnosci'] = auto_settings.get('status_platnosci', 'oplacony')
                        ai_result['requires_matching'] = auto_settings.get('requires_matching', True)
                        logger.info(f"✅ Sequential: Advance payment auto-configured (confidence: {classification_result.confidence:.2f})")
                        
                    elif classification_result.document_type == 'nota_obciazeniowa':
                        ai_result['typ'] = auto_settings.get('typ', 'Nota obciążeniowa')
                        ai_result['is_debit_note'] = True
                        ai_result['status_platnosci'] = auto_settings.get('status_platnosci', 'nieoplacony')
                        ai_result['kategoria'] = auto_settings.get('auto_kategoria', ai_result.get('kategoria', 'Korekty i noty'))
                        logger.info(f"✅ Sequential: Debit note auto-configured (confidence: {classification_result.confidence:.2f})")
                        
                    else:  # faktura
                        ai_result['typ'] = auto_settings.get('typ', ai_result.get('typ', 'Faktura'))
                        ai_result['is_paragon'] = False
                        ai_result['status_platnosci'] = auto_settings.get('status_platnosci', ai_result.get('status_platnosci', 'nieoplacony'))
                        
                    # Add classification metadata
                    ai_result['sequential_classification'] = {
                        'document_type': classification_result.document_type,
                        'confidence': classification_result.confidence,
                        'reasoning': classification_result.reasoning,
                        'auto_configured': True
                    }
                    
                else:
                    # Fallback to legacy paragon detection
                    if is_paragon:
                        ai_result['typ'] = 'Paragon'  # 🚀 SERENA: Use 'Paragon' as defined in system_memory.py
                        ai_result['is_paragon'] = True
                        # 🆕 2025-08-13: Set paragon-specific defaults
                        ai_result['kategoria'] = ai_result.get('kategoria', 'Koszty centrala')
                        ai_result['typ_kosztu'] = ai_result.get('typ_kosztu', 'Zmienny')
                        ai_result['lokal'] = ai_result.get('lokal', 'CENTRALA')
                        ai_result['termin_platnosci'] = ''  # Clear payment terms for receipts
                        # Note: Keep numer_konta if found - useful for tracking even for receipts
                        logger.info("✅ SERENA: Legacy paragon detection - auto-configured")
                    else:
                        ai_result['typ'] = ai_result.get('typ', 'Faktura')
                        ai_result['is_paragon'] = False
                        # 🚨 FIX: Domyślny status płatności dla faktur
                        ai_result['status_platnosci'] = ai_result.get('status_platnosci', 'Nieopłacona')
                        logger.info(f"📄 SERENA: Legacy detection - Typ dokumentu: {ai_result['typ']}, Status: {ai_result['status_platnosci']}")
                
                # 🚀 SERENA FIX: Call Universal Parser to get sugestie
                try:
                    from services.universal_parser import parse_document_universal
                    universal_result = parse_document_universal(text, ai_result)
                    
                    # Extract sugestie from Universal Parser result
                    if universal_result and 'sugestie' in universal_result:
                        ai_result['sugestie'] = universal_result['sugestie']
                        logger.info(f"💡 SERENA: AI Service integrated Universal Parser sugestie: {universal_result['sugestie']}")
                    else:
                        logger.info("💡 SERENA: No sugestie from Universal Parser")
                        
                except Exception as e:
                    logger.error(f"❌ SERENA: Error calling Universal Parser: {e}")
                
                # 🚀 SERENA: Integrate advance payment detection
                try:
                    from services.advance_payment_service import enhance_ai_detection_with_advances
                    ai_result = enhance_ai_detection_with_advances(ai_result, text)
                    logger.info(f"✅ SERENA: Advance payment analysis integrated")
                except ImportError:
                    logger.warning("⚠️ SERENA: Advance payment service not available")
                except Exception as e:
                    logger.error(f"❌ SERENA: Error in advance payment detection: {e}")
                
                logger.info(f"AI analysis successful for text ({len(text)} chars)")
                return ai_result
            else:
                # 🚀 SERENA FIX: Fallback for failed AI analysis - create minimal data for manual editing
                logger.warning(f"AI analysis returned no results for text ({len(text)} chars)")
                
                # If it's a paragon, be more lenient - create minimal paragon data
                if is_paragon:
                    logger.info("🎯 SERENA: Creating fallback paragon data for manual editing")
                    fallback_data = {
                        'kontrahent': '[PARAGON] - Do uzupełnienia',
                        'brutto': 0.0,
                        'kwota_netto': 0.0,
                        'vat': 0.0,
                        'data_wystawienia': '2025-08-13',
                        'typ': 'Paragon',  # 🚀 SERENA: Use 'Paragon' as defined in system_memory.py
                        'is_paragon': True,
                        'status_platnosci': 'Opłacona',     # 🚀 SERENA: Paragons are paid receipts
                        'nip': '',
                        'numer_faktury': '',
                        'ocr_text_preview': text[:500] if text else '',
                        'needs_manual_edit': True,
                        # 🆕 2025-08-13: Add paragon-specific defaults
                        'kategoria': 'Koszty centrala',
                        'typ_kosztu': 'Zmienny',
                        'lokal': 'CENTRALA',
                        'termin_platnosci': '',  # Paragons typically don't have payment terms
                        'numer_konta': ''        # Paragons don't need bank account number
                    }
                    logger.info("✅ SERENA: Fallback paragon data created - ready for manual editing")
                    return fallback_data
                
                # For invoices with short OCR text (< 100 chars), also be lenient
                if len(text) < 100:
                    logger.info("🎯 SERENA: Creating fallback data for short OCR text")
                    fallback_data = {
                        'kontrahent': '[OCR SŁABY] - Do uzupełnienia',
                        'brutto': 0.0,
                        'kwota_netto': 0.0,
                        'vat': 0.0,
                        'data_wystawienia': '2025-08-13',
                        'typ': 'Faktura',
                        'is_paragon': False,
                        'status_platnosci': 'Nieopłacona',
                        'nip': '',
                        'numer_faktury': '',
                        'ocr_text_preview': text[:500] if text else '',
                        'needs_manual_edit': True
                    }
                    logger.info("✅ SERENA: Fallback invoice data created - ready for manual editing")
                    return fallback_data
                
                return None
                
        except Exception as e:
            logger.error(f"Error in AI analysis: {e}")
            return None
    
    def analyze_with_confidence(self, text: str) -> tuple[Optional[Dict], float]:
        """
        Analyze text and return results with confidence score
        
        Args:
            text: Text to analyze
            
        Returns:
            Tuple of (analysis_result, confidence_score)
        """
        try:
            result = self.analyze_invoice_text(text)
            
            if result:
                confidence = self._calculate_analysis_confidence(result, text)
                return result, confidence
            else:
                return None, 0.0
                
        except Exception as e:
            logger.error(f"Error in AI analysis with confidence: {e}")
            return None, 0.0
    
    def _calculate_analysis_confidence(self, ai_result: Dict, original_text: str) -> float:
        """
        Calculate confidence score for AI analysis results
        
        Args:
            ai_result: AI analysis results
            original_text: Original text that was analyzed
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        confidence_factors = []
        
        # Check if required fields are extracted
        required_fields = ['kontrahent', 'brutto', 'data_wystawienia']
        filled_required = sum(1 for field in required_fields if ai_result.get(field))
        confidence_factors.append((filled_required / len(required_fields)) * 0.4)
        
        # Check if optional fields are extracted
        optional_fields = ['numer_faktury', 'nip', 'kwota_netto', 'vat', 'termin_platnosci']
        filled_optional = sum(1 for field in optional_fields if ai_result.get(field))
        confidence_factors.append((filled_optional / len(optional_fields)) * 0.2)
        
        # Check data quality
        data_quality_score = self._assess_data_quality(ai_result, original_text)
        confidence_factors.append(data_quality_score * 0.3)
        
        # Check text coverage (how much of the original text seems to be understood)
        coverage_score = self._assess_text_coverage(ai_result, original_text)
        confidence_factors.append(coverage_score * 0.1)
        
        return sum(confidence_factors)
    
    def _assess_data_quality(self, ai_result: Dict, original_text: str) -> float:
        """
        Assess the quality of extracted data
        
        Args:
            ai_result: AI analysis results
            original_text: Original text
            
        Returns:
            Quality score between 0.0 and 1.0
        """
        quality_indicators = 0
        total_indicators = 5
        
        # Check if kontrahent looks reasonable (not too short, not gibberish)
        kontrahent = ai_result.get('kontrahent', '')
        if kontrahent and len(kontrahent) > 3 and not kontrahent.isdigit():
            quality_indicators += 1
            
        # Check if amounts are reasonable
        brutto = ai_result.get('brutto', 0)
        if isinstance(brutto, (int, float)) and brutto > 0:
            quality_indicators += 1
            
        # Check if date looks like a date
        data_wystawienia = ai_result.get('data_wystawienia', '')
        if data_wystawienia and self._is_valid_date_format(data_wystawienia):
            quality_indicators += 1
            
        # Check if NIP looks like a valid NIP (if present)
        nip = ai_result.get('nip', '')
        if not nip or self._is_valid_nip_format(nip):
            quality_indicators += 1
            
        # Check for internal consistency (netto + vat ≈ brutto)
        if self._check_amount_consistency(ai_result):
            quality_indicators += 1
            
        return quality_indicators / total_indicators
    
    def _assess_text_coverage(self, ai_result: Dict, original_text: str) -> float:
        """
        Assess how well the AI results cover the original text
        
        Args:
            ai_result: AI analysis results  
            original_text: Original text
            
        Returns:
            Coverage score between 0.0 and 1.0
        """
        if not original_text:
            return 0.0
            
        text_lower = original_text.lower()
        coverage_indicators = 0
        total_indicators = 4
        
        # Check if kontrahent appears in original text
        kontrahent = ai_result.get('kontrahent', '').lower()
        if kontrahent and kontrahent in text_lower:
            coverage_indicators += 1
            
        # Check if amounts appear in original text
        brutto = str(ai_result.get('brutto', '')).replace('.', ',')
        if brutto and brutto in original_text.replace('.', ','):
            coverage_indicators += 1
            
        # Check if invoice number appears (if extracted)
        numer_faktury = ai_result.get('numer_faktury', '')
        if not numer_faktury or numer_faktury in original_text:
            coverage_indicators += 1
            
        # Check if NIP appears (if extracted)
        nip = ai_result.get('nip', '')
        if not nip or nip in original_text:
            coverage_indicators += 1
            
        return coverage_indicators / total_indicators
    
    def _is_valid_date_format(self, date_str: str) -> bool:
        """Check if string looks like a valid date"""
        if not date_str:
            return False
            
        import re
        date_patterns = [
            r'\d{4}-\d{2}-\d{2}',      # YYYY-MM-DD
            r'\d{2}\.\d{2}\.\d{4}',    # DD.MM.YYYY
            r'\d{2}-\d{2}-\d{4}',      # DD-MM-YYYY
            r'\d{2}/\d{2}/\d{4}'       # DD/MM/YYYY
        ]
        
        return any(re.match(pattern, date_str) for pattern in date_patterns)
    
    def _is_valid_nip_format(self, nip: str) -> bool:
        """Check if string looks like a valid Polish NIP"""
        if not nip:
            return True  # Empty NIP is okay
            
        import re
        # Basic NIP format check - 10 digits, possibly with dashes
        clean_nip = re.sub(r'[^\d]', '', nip)
        return len(clean_nip) == 10 and clean_nip.isdigit()
    
    def _check_amount_consistency(self, ai_result: Dict) -> bool:
        """Check if netto + vat ≈ brutto"""
        try:
            netto = float(ai_result.get('kwota_netto', 0) or 0)
            vat = float(ai_result.get('vat', 0) or 0)  
            brutto = float(ai_result.get('brutto', 0) or 0)
            
            if netto == 0 or brutto == 0:
                return True  # Can't check consistency if amounts are missing
                
            calculated_brutto = netto + vat
            difference = abs(calculated_brutto - brutto)
            
            # Allow small rounding differences
            return difference < 0.5
            
        except (ValueError, TypeError):
            return True  # If we can't convert to numbers, assume it's okay
    
    def validate_analysis_result(self, ai_result: Dict) -> Dict[str, Any]:
        """
        Validate AI analysis result and provide quality metrics
        
        Args:
            ai_result: AI analysis result to validate
            
        Returns:
            Dictionary with validation results
        """
        validation = {
            'is_valid': False,
            'confidence': 0.0,
            'completeness_score': 0.0,
            'quality_score': 0.0,
            'required_fields_filled': 0,
            'optional_fields_filled': 0,
            'issues': []
        }
        
        if not ai_result:
            validation['issues'].append('No AI analysis result provided')
            return validation
            
        # Check required fields
        required_fields = ['kontrahent', 'brutto', 'data_wystawienia']
        filled_required = sum(1 for field in required_fields if ai_result.get(field))
        validation['required_fields_filled'] = filled_required
        
        if filled_required < len(required_fields):
            missing = [field for field in required_fields if not ai_result.get(field)]
            validation['issues'].append(f'Missing required fields: {", ".join(missing)}')
            
        # Check optional fields
        optional_fields = ['numer_faktury', 'nip', 'kwota_netto', 'vat']
        validation['optional_fields_filled'] = sum(1 for field in optional_fields if ai_result.get(field))
        
        # Calculate scores
        validation['completeness_score'] = (filled_required / len(required_fields)) * 0.7 + \
                                         (validation['optional_fields_filled'] / len(optional_fields)) * 0.3
        
        validation['quality_score'] = self._assess_data_quality(ai_result, '')
        validation['confidence'] = (validation['completeness_score'] + validation['quality_score']) / 2
        
        # Determine validity
        validation['is_valid'] = (
            validation['confidence'] > self.confidence_threshold and
            len(validation['issues']) == 0
        )
        
        return validation
    
    def get_ai_stats(self) -> Dict[str, Any]:
        """
        Get AI service statistics
        
        Returns:
            Dictionary with AI service statistics
        """
        return {
            'service_name': 'AIService',
            'model': self.model,
            'confidence_threshold': self.confidence_threshold,
            'supports_confidence_scoring': True,
            'supports_validation': True,
            'required_fields': ['kontrahent', 'brutto', 'data_wystawienia'],
            'optional_fields': ['numer_faktury', 'nip', 'kwota_netto', 'vat', 'termin_platnosci']
        }
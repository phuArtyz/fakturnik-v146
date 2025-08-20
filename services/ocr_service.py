#!/usr/bin/env python3
"""
OCR Service - Enhanced with OpenAI Vision API
Handles text extraction from PDF documents using OpenAI Vision API (v1.5 integration)
"""

import logging
from typing import Optional, Tuple, Dict, Any
import os

# Try import OpenAI OCR service from v1.5
try:
    from .openai_ocr_service import OpenAIOCRService
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

logger = logging.getLogger(__name__)


class OCRService:
    """
    Enhanced OCR service with OpenAI Vision API integration
    Priority: OpenAI Vision > Google Document AI > Fallback
    """
    
    def __init__(self):
        """Initialize OCR service with OpenAI integration"""
        self.openai_ocr = None
        if OPENAI_AVAILABLE:
            try:
                self.openai_ocr = OpenAIOCRService()
                logger.info("✅ OpenAI Vision OCR service initialized")
            except Exception as e:
                logger.warning(f"OpenAI OCR initialization failed: {e}")
        
        self.ocr_engines = ['openai_vision', 'google_document_ai', 'fallback_ocr']
        
    def extract_text_from_pdf(self, file_path: str) -> Optional[str]:
        """
        Extract text from PDF file using enhanced OCR with OpenAI Vision API priority
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Extracted text string or None if extraction failed
        """
        # 1. Try OpenAI Vision API first (95%+ accuracy for Polish invoices)
        if self.openai_ocr and os.getenv("OPENAI_API_KEY"):
            try:
                logger.info(f"🤖 Trying OpenAI Vision API for {file_path}")
                result = self.openai_ocr.extract_text(file_path)
                if result and result.get("text"):
                    text = result["text"]
                    confidence = result.get("confidence", 0)
                    logger.info(f"✅ OpenAI Vision extracted {len(text)} characters (confidence: {confidence}%)")
                    return text
                else:
                    logger.warning("OpenAI Vision returned empty text, trying fallback")
            except Exception as e:
                logger.warning(f"OpenAI Vision failed: {e}, trying fallback")
        
        # 2. Fallback to existing PDF processor (Google Document AI + others)
        try:
            from processors.pdf_processor import extract_text_from_document
            
            logger.info(f"📄 Trying existing PDF processor for {file_path}")
            result = extract_text_from_document(file_path)
            
            # Handle both tuple and string returns from processor
            if isinstance(result, tuple):
                text, metadata = result
                if text:
                    logger.info(f"✅ PDF processor extracted {len(text)} characters from {file_path}")
                    return text
                else:
                    logger.warning(f"PDF processor returned empty text for {file_path}")
                    return None
            elif isinstance(result, str) and result:
                logger.info(f"✅ PDF processor extracted {len(result)} characters from {file_path}")
                return result
            else:
                logger.warning(f"PDF processor extraction failed for {file_path}")
                return None
                
        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {e}")
            return None
    
    def extract_text_with_confidence(self, file_path: str) -> Tuple[Optional[str], float]:
        """
        Extract text with confidence score
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Tuple of (extracted_text, confidence_score)
        """
        try:
            text = self.extract_text_from_pdf(file_path)
            
            if text:
                # Calculate basic confidence based on text quality indicators
                confidence = self._calculate_text_confidence(text)
                return text, confidence
            else:
                return None, 0.0
                
        except Exception as e:
            logger.error(f"Error extracting text with confidence from {file_path}: {e}")
            return None, 0.0
    
    def _calculate_text_confidence(self, text: str) -> float:
        """
        Calculate confidence score for extracted text
        
        Args:
            text: Extracted text string
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        if not text:
            return 0.0
            
        # Basic confidence indicators
        confidence_factors = []
        
        # Length factor - longer text usually means better extraction
        length_score = min(1.0, len(text) / 500)  # Assume 500 chars is good
        confidence_factors.append(length_score * 0.3)
        
        # Word ratio - check if we have reasonable words
        words = text.split()
        if words:
            # Check for common Polish/English words or patterns
            valid_words = sum(1 for word in words if len(word) > 2)
            word_ratio = valid_words / len(words)
            confidence_factors.append(word_ratio * 0.4)
        
        # Character variety - good OCR should have variety of characters
        unique_chars = len(set(text.lower()))
        char_variety = min(1.0, unique_chars / 20)  # 20 different chars is good
        confidence_factors.append(char_variety * 0.2)
        
        # Structural indicators - look for invoice-like patterns
        structural_score = self._check_structural_patterns(text)
        confidence_factors.append(structural_score * 0.1)
        
        return sum(confidence_factors)
    
    def _check_structural_patterns(self, text: str) -> float:
        """
        Check for structural patterns that indicate good OCR of invoices
        
        Args:
            text: Extracted text
            
        Returns:
            Structural confidence score (0.0 - 1.0)
        """
        indicators = 0
        total_indicators = 6
        
        text_lower = text.lower()
        
        # Look for common invoice patterns
        if any(word in text_lower for word in ['faktura', 'invoice', 'rachunek']):
            indicators += 1
            
        if any(word in text_lower for word in ['nip', 'tax id', 'vat']):
            indicators += 1
            
        if any(word in text_lower for word in ['kwota', 'suma', 'total', 'amount']):
            indicators += 1
            
        # Look for date patterns
        import re
        date_patterns = [
            r'\d{2}[.-]\d{2}[.-]\d{4}',  # DD.MM.YYYY or DD-MM-YYYY
            r'\d{4}[.-]\d{2}[.-]\d{2}',  # YYYY.MM.DD or YYYY-MM-DD
            r'\d{2}/\d{2}/\d{4}'         # DD/MM/YYYY
        ]
        
        if any(re.search(pattern, text) for pattern in date_patterns):
            indicators += 1
            
        # Look for currency patterns
        currency_patterns = [
            r'\d+[.,]\d{2}\s*(zł|PLN|EUR|USD)',
            r'\d+\s*(zł|PLN|EUR|USD)',
        ]
        
        if any(re.search(pattern, text) for pattern in currency_patterns):
            indicators += 1
            
        # Look for number patterns (might be amounts, IDs, etc.)
        if re.search(r'\d+', text):
            indicators += 1
            
        return indicators / total_indicators
    
    def validate_extracted_text(self, text: str) -> Dict[str, Any]:
        """
        Validate extracted text and provide quality metrics
        
        Args:
            text: Extracted text to validate
            
        Returns:
            Dictionary with validation results
        """
        validation_result = {
            'is_valid': False,
            'confidence': 0.0,
            'character_count': 0,
            'word_count': 0,
            'has_structural_patterns': False,
            'issues': []
        }
        
        if not text:
            validation_result['issues'].append('No text extracted')
            return validation_result
            
        validation_result['character_count'] = len(text)
        validation_result['word_count'] = len(text.split())
        validation_result['confidence'] = self._calculate_text_confidence(text)
        
        # Check for minimum requirements
        if len(text) < 50:
            validation_result['issues'].append('Text too short (< 50 characters)')
        
        if validation_result['word_count'] < 10:
            validation_result['issues'].append('Too few words (< 10)')
            
        # Check for structural patterns
        structural_score = self._check_structural_patterns(text)
        validation_result['has_structural_patterns'] = structural_score > 0.3
        
        if not validation_result['has_structural_patterns']:
            validation_result['issues'].append('No recognizable invoice patterns found')
            
        # Determine if text is valid
        validation_result['is_valid'] = (
            validation_result['confidence'] > 0.4 and
            len(validation_result['issues']) == 0
        )
        
        return validation_result
    
    def get_ocr_stats(self) -> Dict[str, Any]:
        """
        Get OCR service statistics
        
        Returns:
            Dictionary with OCR statistics
        """
        return {
            'service_name': 'OCRService',
            'available_engines': self.ocr_engines,
            'primary_engine': 'google_document_ai',
            'supports_confidence': True,
            'supports_validation': True
        }
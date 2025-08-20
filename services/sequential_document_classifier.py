#!/usr/bin/env python3
"""
Sequential Document Classifier - MCP Sequential Thinking Enhanced
System klasyfikacji dokumentów z inteligentnym rozpoznawaniem paragonów, zaliczek i not
"""

import logging
import re
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from datetime import datetime
from services.mcp_sequential_service import get_mcp_sequential_service

logger = logging.getLogger(__name__)


@dataclass
class DocumentClassification:
    """Document classification result"""
    document_type: str  # 'faktura', 'paragon', 'zaliczka', 'nota_obciazeniowa'
    confidence: float
    auto_settings: Dict[str, Any]
    reasoning: str
    sequential_steps: List[Dict[str, Any]]


class SequentialDocumentClassifier:
    """
    System klasyfikacji dokumentów z Sequential Thinking
    Provides intelligent document type detection and auto-configuration
    """
    
    def __init__(self):
        """Initialize Sequential Document Classifier"""
        self.mcp_service = get_mcp_sequential_service()
        
        # Document type patterns
        self.paragon_patterns = [
            r'paragon\s+fiskalny',
            r'paragon',
            r'bon\s+fiskalny',
            r'rachunek',
            r'towar\s+wydano',
            r'kasa\s+fiskalna',
            r'nr\s+kasy',
            r'terminal\s+pos'
        ]
        
        self.advance_payment_patterns = [
            r'zaliczk[aei]',
            # r'przedpłat[aey]',  # USUNIĘTO - "przedpłata" to sposób płatności, nie typ dokumentu
            r'advance\s+payment',
            r'down\s+payment',
            r'częściowa\s+płatność',
            r'partial\s+payment',
            r'akonto',
            r'zadatek',
            r'wpłata\s+częściowa',
            r'przedp\u0142at[aei]',
            r'wp\u0142at[aei]\s+zaliczk[aei]',
            r'na\s+rachunek\s+faktury',
            r'advance\s+payment',
            r'prepayment'
        ]
        
        self.debit_note_patterns = [
            r'nota\s+obci\u0105\u017ceniowa',
            r'nota\s+debet',
            r'debit\s+note',
            r'obci\u0105\u017cenie',
            r'dodatkowe\s+op\u0142aty',
            r'korekta\s+w\s+g\u00f3r\u0119'
        ]
    
    def sequential_classify_document(self, extracted_text: str, ocr_data: Dict[str, Any]) -> DocumentClassification:
        """
        Use Sequential Thinking to classify document type and auto-configure settings
        
        Args:
            extracted_text: Raw text from OCR
            ocr_data: Structured OCR data (amounts, entities, etc.)
            
        Returns:
            DocumentClassification with type, confidence, and auto-settings
        """
        try:
            logger.info("🧠 Sequential document classification started...")
            
            # Prepare context for Sequential Thinking
            context = {
                "text_length": len(extracted_text),
                "text_sample": extracted_text[:500],
                "ocr_entities": ocr_data.get('entities', {}),
                "amounts": ocr_data.get('amounts', {}),
                "goal": "Classify document type and auto-configure settings"
            }
            
            # Step 1: Text Pattern Analysis
            step1 = self._sequential_step(
                thought="Analyzing text patterns for document type indicators",
                step_number=1,
                total_steps=5,
                context=context
            )
            
            pattern_analysis = self._analyze_text_patterns(extracted_text)
            
            # Step 2: Structural Analysis
            step2 = self._sequential_step(
                thought="Examining document structure and required fields presence",
                step_number=2,
                total_steps=5,
                context={**context, "pattern_analysis": pattern_analysis}
            )
            
            structural_analysis = self._analyze_document_structure(extracted_text, ocr_data)
            
            # Step 3: Business Logic Validation
            step3 = self._sequential_step(
                thought="Validating business logic and legal requirements for document type",
                step_number=3,
                total_steps=5,
                context={**context, "structural_analysis": structural_analysis}
            )
            
            business_validation = self._validate_business_logic(pattern_analysis, structural_analysis)
            
            # Step 4: Confidence Scoring
            step4 = self._sequential_step(
                thought="Calculating confidence scores for each document type possibility",
                step_number=4,
                total_steps=5,
                context={**context, "business_validation": business_validation}
            )
            
            confidence_scores = self._calculate_confidence_scores(
                pattern_analysis, structural_analysis, business_validation
            )
            
            # Step 5: Final Classification & Auto-Configuration
            step5 = self._sequential_step(
                thought="Making final classification decision and configuring auto-settings",
                step_number=5,
                total_steps=5,
                context={**context, "confidence_scores": confidence_scores}
            )
            
            # Determine final classification
            best_type = max(confidence_scores, key=confidence_scores.get)
            confidence = confidence_scores[best_type]
            
            # Generate auto-settings based on classification
            auto_settings = self._generate_auto_settings(best_type, confidence, ocr_data)
            
            # Create reasoning
            reasoning = self._generate_reasoning(best_type, confidence, pattern_analysis)
            
            result = DocumentClassification(
                document_type=best_type,
                confidence=confidence,
                auto_settings=auto_settings,
                reasoning=reasoning,
                sequential_steps=[step1, step2, step3, step4, step5]
            )
            
            logger.info(f"✅ Document classified as: {best_type} (confidence: {confidence:.2f})")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error in sequential document classification: {e}")
            # Fallback to basic classification
            return self._fallback_classification(extracted_text)
    
    def _analyze_text_patterns(self, text: str) -> Dict[str, Any]:
        """Analyze text patterns for document type indicators"""
        text_lower = text.lower()
        
        pattern_scores = {
            'paragon': 0,
            'zaliczka': 0,
            'nota_obciazeniowa': 0,
            'faktura': 0
        }
        
        # Check paragon patterns
        for pattern in self.paragon_patterns:
            if re.search(pattern, text_lower, re.IGNORECASE):
                pattern_scores['paragon'] += 1
                
        # Check advance payment patterns  
        for pattern in self.advance_payment_patterns:
            if re.search(pattern, text_lower, re.IGNORECASE):
                pattern_scores['zaliczka'] += 1
                
        # Check debit note patterns
        for pattern in self.debit_note_patterns:
            if re.search(pattern, text_lower, re.IGNORECASE):
                pattern_scores['nota_obciazeniowa'] += 1
                
        # Default to faktura if no specific patterns
        if all(score == 0 for score in pattern_scores.values()):
            pattern_scores['faktura'] = 1
            
        return {
            'pattern_scores': pattern_scores,
            'total_patterns_found': sum(pattern_scores.values()),
            'strongest_indicator': max(pattern_scores, key=pattern_scores.get)
        }
    
    def _analyze_document_structure(self, text: str, ocr_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze document structure for classification clues"""
        structure = {
            'has_vat_number': bool(ocr_data.get('nip')),
            'has_bank_account': bool(ocr_data.get('numer_konta')),
            'has_due_date': 'termin' in text.lower(),
            'has_amounts': bool(ocr_data.get('kwota_brutto', 0) > 0),
            'has_contractor': bool(ocr_data.get('kontrahent')),
            'text_length': len(text)
        }
        
        # Paragony usually don't have bank accounts or due dates
        structure['paragon_indicators'] = (
            not structure['has_bank_account'] and 
            not structure['has_due_date'] and
            structure['text_length'] < 1000
        )
        
        # Zaliczki often reference future invoices
        structure['advance_indicators'] = (
            'faktur' in text.lower() and
            any(word in text.lower() for word in ['zaliczka', 'wpłata'])
        )
        
        return structure
    
    def _validate_business_logic(self, pattern_analysis: Dict, structural_analysis: Dict) -> Dict[str, Any]:
        """Validate business logic for document classification"""
        validation = {
            'paragon_valid': (
                pattern_analysis['pattern_scores']['paragon'] > 0 and
                structural_analysis['paragon_indicators']
            ),
            'zaliczka_valid': (
                pattern_analysis['pattern_scores']['zaliczka'] > 0 or
                structural_analysis['advance_indicators']
            ),
            'nota_valid': (
                pattern_analysis['pattern_scores']['nota_obciazeniowa'] > 0 and
                structural_analysis['has_contractor']
            ),
            'faktura_valid': (
                structural_analysis['has_contractor'] and
                structural_analysis['has_amounts']
            )
        }
        
        return validation
    
    def _calculate_confidence_scores(self, pattern_analysis: Dict, structural_analysis: Dict, 
                                   business_validation: Dict) -> Dict[str, float]:
        """Calculate confidence scores for each document type"""
        scores = {}
        
        # Paragon confidence
        paragon_score = 0.0
        if business_validation['paragon_valid']:
            paragon_score += 0.4
        paragon_score += pattern_analysis['pattern_scores']['paragon'] * 0.3
        if structural_analysis['paragon_indicators']:
            paragon_score += 0.3
        scores['paragon'] = min(paragon_score, 1.0)
        
        # Zaliczka confidence
        zaliczka_score = 0.0
        if business_validation['zaliczka_valid']:
            zaliczka_score += 0.4
        zaliczka_score += pattern_analysis['pattern_scores']['zaliczka'] * 0.4
        if structural_analysis['advance_indicators']:
            zaliczka_score += 0.2
        scores['zaliczka'] = min(zaliczka_score, 1.0)
        
        # Nota obciążeniowa confidence
        nota_score = 0.0
        if business_validation['nota_valid']:
            nota_score += 0.5
        nota_score += pattern_analysis['pattern_scores']['nota_obciazeniowa'] * 0.5
        scores['nota_obciazeniowa'] = min(nota_score, 1.0)
        
        # Faktura confidence (default)
        faktura_score = 0.3  # Base confidence for faktura
        if business_validation['faktura_valid']:
            faktura_score += 0.3
        # Reduce if other types have strong indicators
        max_other_score = max(scores['paragon'], scores['zaliczka'], scores['nota_obciazeniowa'])
        if max_other_score > 0.6:
            faktura_score = max(0.1, faktura_score - max_other_score)
        scores['faktura'] = faktura_score
        
        return scores
    
    def _generate_auto_settings(self, doc_type: str, confidence: float, ocr_data: Dict) -> Dict[str, Any]:
        """Generate auto-settings based on document classification"""
        settings = {}
        
        if doc_type == 'paragon' and confidence > 0.7:
            settings.update({
                'typ': 'Faktura uproszczona',
                'status_platnosci': 'oplacony',
                'hide_fields': ['termin_platnosci', 'numer_konta'],
                'auto_kategoria': 'Koszty centrala',
                'auto_lokal': 'CENTRALA',
                'reasoning': 'Paragon automatycznie oznaczony jako opłacony'
            })
            
        elif doc_type == 'zaliczka' and confidence > 0.6:
            settings.update({
                'typ': 'Zaliczka',
                'status_platnosci': 'oplacony',
                'requires_matching': True,
                'search_for_invoice': True,
                'reasoning': 'Zaliczka wymaga dopasowania do faktury'
            })
            
        elif doc_type == 'nota_obciazeniowa' and confidence > 0.6:
            settings.update({
                'typ': 'Nota obciążeniowa',
                'status_platnosci': 'nieoplacony',
                'auto_kategoria': 'Korekty i noty',
                'reasoning': 'Nota obciążeniowa rozpoznana automatycznie'
            })
            
        else:  # faktura
            settings.update({
                'typ': 'Faktura',
                'status_platnosci': 'nieoplacony',
                'reasoning': 'Standardowa faktura'
            })
            
        return settings
    
    def _generate_reasoning(self, doc_type: str, confidence: float, pattern_analysis: Dict) -> str:
        """Generate human-readable reasoning for classification"""
        strongest = pattern_analysis['strongest_indicator']
        patterns_found = pattern_analysis['total_patterns_found']
        
        if doc_type == 'paragon':
            return f"Rozpoznano paragon (pewność: {confidence:.1%}) na podstawie {patterns_found} wskaźników tekstowych"
        elif doc_type == 'zaliczka':
            return f"Rozpoznano zaliczę (pewność: {confidence:.1%}) - wymaga dopasowania do faktury"
        elif doc_type == 'nota_obciazeniowa':
            return f"Rozpoznano notę obciążeniową (pewność: {confidence:.1%})"
        else:
            return f"Sklasyfikowano jako standardową fakturę (pewność: {confidence:.1%})"
    
    def _sequential_step(self, thought: str, step_number: int, total_steps: int, 
                        context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute sequential thinking step for document classification"""
        return self.mcp_service._think_step(thought, step_number, total_steps, context)
    
    def _fallback_classification(self, text: str) -> DocumentClassification:
        """Fallback classification when Sequential Thinking fails"""
        # Simple pattern matching fallback
        text_lower = text.lower()
        
        if any(pattern in text_lower for pattern in ['paragon', 'bon fiskalny']):
            doc_type = 'paragon'
            confidence = 0.8
        elif any(pattern in text_lower for pattern in ['zaliczka']):
            doc_type = 'zaliczka'
            confidence = 0.7
        elif any(pattern in text_lower for pattern in ['nota obciążeniowa', 'debit note']):
            doc_type = 'nota_obciazeniowa'
            confidence = 0.7
        else:
            doc_type = 'faktura'
            confidence = 0.6
            
        auto_settings = self._generate_auto_settings(doc_type, confidence, {})
        
        return DocumentClassification(
            document_type=doc_type,
            confidence=confidence,
            auto_settings=auto_settings,
            reasoning=f"Fallback classification: {doc_type}",
            sequential_steps=[]
        )


# Singleton instance
_document_classifier = None

def get_sequential_document_classifier() -> SequentialDocumentClassifier:
    """Get singleton Sequential Document Classifier instance"""
    global _document_classifier
    if _document_classifier is None:
        _document_classifier = SequentialDocumentClassifier()
    return _document_classifier
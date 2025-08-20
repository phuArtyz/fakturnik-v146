#!/usr/bin/env python3
"""
Advance Payment Classifier - Sequential Thinking Enhanced
Specialized classifier for detecting advance payments in documents using MCP Sequential Thinking
"""

import logging
import re
import json
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass

from services.mcp_sequential_service import get_mcp_sequential_service

logger = logging.getLogger(__name__)


@dataclass
class AdvancePaymentClassification:
    """Result of advance payment classification"""
    is_advance_payment: bool
    confidence: float
    payment_type: str  # percentage, fixed_amount, milestone
    extracted_terms: Dict[str, Any]
    indicators: List[str]
    reasoning: str
    sequential_analysis: Dict[str, Any]
    risk_assessment: Dict[str, Any]


class AdvancePaymentClassifier:
    """
    Sequential Thinking Enhanced Advance Payment Classifier
    
    Uses structured 5-step Sequential Thinking process to:
    1. Analyze document structure and content
    2. Identify payment-related patterns and keywords
    3. Extract payment terms and conditions
    4. Assess payment type and risk factors
    5. Generate classification with confidence score
    """
    
    def __init__(self):
        """Initialize advance payment classifier"""
        self.mcp_service = get_mcp_sequential_service()
        self.advance_keywords = [
            'zaliczka', 'advance payment', 'down payment',
            'częściowa płatność', 'partial payment', 'advance', 'prepayment',
            'zadatek', 'wpłata częściowa', 'akonto', 'rata'
        ]
        # NOTE: 'przedpłata' removed - it's a payment method, not advance payment type
        self.percentage_patterns = [
            r'(\d+)%\s*(?:zaliczk|advance)',
            r'(?:zaliczk|advance).*?(\d+)%',
            r'(\d+)\s*procent',
            r'(\d{1,2})/100'
        ]
        self.amount_patterns = [
            r'(\d+(?:[,\.]\d{2})?)\s*(?:zł|PLN|€|EUR|\$|USD)',
            r'kwota.*?(\d+(?:[,\.]\d{2})?)',
            r'(\d+(?:[,\.]\d{2})?)\s*jako\s*zaliczk'
        ]
        logger.info("🧠 AdvancePaymentClassifier initialized with Sequential Thinking")
    
    def sequential_classify_document(self, document_text: str, ocr_data: Dict[str, Any], 
                                   extracted_data: Dict[str, Any]) -> AdvancePaymentClassification:
        """
        Main classification method using Sequential Thinking
        
        Args:
            document_text: Raw extracted text from document
            ocr_data: OCR processing results
            extracted_data: Already extracted invoice data
            
        Returns:
            AdvancePaymentClassification with detailed analysis
        """
        try:
            logger.info("🧠 Starting Sequential Thinking advance payment classification...")
            
            # Clear thinking history for fresh analysis
            self.mcp_service.clear_thinking_history()
            
            # Step 1: Document Structure Analysis
            step1_result = self._step1_document_structure_analysis(document_text, ocr_data)
            
            # Step 2: Payment Pattern Recognition
            step2_result = self._step2_payment_pattern_recognition(document_text, extracted_data)
            
            # Step 3: Payment Terms Extraction
            step3_result = self._step3_payment_terms_extraction(document_text, step2_result)
            
            # Step 4: Risk and Type Assessment
            step4_result = self._step4_risk_and_type_assessment(step3_result, extracted_data)
            
            # Step 5: Final Classification and Confidence
            step5_result = self._step5_final_classification(
                step1_result, step2_result, step3_result, step4_result
            )
            
            # Compile sequential analysis
            sequential_analysis = {
                "step1_structure": step1_result,
                "step2_patterns": step2_result,
                "step3_terms": step3_result,
                "step4_assessment": step4_result,
                "step5_classification": step5_result,
                "thinking_history": self.mcp_service.get_thinking_history(),
                "analysis_timestamp": datetime.now().isoformat()
            }
            
            # Create final classification result
            classification = AdvancePaymentClassification(
                is_advance_payment=step5_result["is_advance_payment"],
                confidence=step5_result["confidence"],
                payment_type=step4_result["payment_type"],
                extracted_terms=step3_result["terms"],
                indicators=step2_result["indicators"],
                reasoning=step5_result["reasoning"],
                sequential_analysis=sequential_analysis,
                risk_assessment=step4_result["risk_assessment"]
            )
            
            logger.info(f"✅ Sequential classification completed: {classification.is_advance_payment} "
                       f"(confidence: {classification.confidence:.2f})")
            
            return classification
            
        except Exception as e:
            logger.error(f"❌ Error in sequential classification: {e}")
            return AdvancePaymentClassification(
                is_advance_payment=False,
                confidence=0.0,
                payment_type="unknown",
                extracted_terms={},
                indicators=[],
                reasoning=f"Classification error: {str(e)}",
                sequential_analysis={"error": str(e)},
                risk_assessment={}
            )
    
    def _step1_document_structure_analysis(self, document_text: str, ocr_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        STEP 1: Analyze document structure and identify key sections
        """
        logger.info("🔍 Step 1: Document structure analysis")
        
        # Use MCP Sequential Thinking for document analysis
        step1_thinking = self.mcp_service._think_step(
            thought="Analyzing document structure to identify invoice sections, payment terms area, and advance payment indicators",
            thought_number=1,
            total_thoughts=5,
            context={
                "document_text": document_text[:500],  # First 500 chars for context
                "ocr_confidence": ocr_data.get("confidence", 0),
                "document_length": len(document_text)
            }
        )
        
        # Analyze document structure
        structure_analysis = {
            "document_length": len(document_text),
            "has_header_section": self._has_header_section(document_text),
            "has_payment_terms": self._has_payment_terms_section(document_text),
            "has_amount_details": self._has_amount_details(document_text),
            "language": self._detect_language(document_text),
            "document_type_indicators": self._identify_document_type(document_text),
            "ocr_quality": ocr_data.get("confidence", 0)
        }
        
        structure_analysis["thinking_step"] = step1_thinking
        return structure_analysis
    
    def _step2_payment_pattern_recognition(self, document_text: str, extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        STEP 2: Recognize payment-related patterns and keywords
        """
        logger.info("🔍 Step 2: Payment pattern recognition")
        
        # Use MCP Sequential Thinking for pattern analysis
        step2_thinking = self.mcp_service._think_step(
            thought="Scanning document for advance payment keywords, percentage patterns, and payment schedule indicators",
            thought_number=2,
            total_thoughts=5,
            context={
                "contractor": extracted_data.get("kontrahent", ""),
                "amount": extracted_data.get("kwota_brutto", ""),
                "invoice_number": extracted_data.get("numer_faktury", "")
            }
        )
        
        text_lower = document_text.lower()
        
        # Keyword analysis
        found_keywords = []
        for keyword in self.advance_keywords:
            if keyword.lower() in text_lower:
                found_keywords.append(keyword)
        
        # Percentage pattern analysis
        percentage_matches = []
        for pattern in self.percentage_patterns:
            matches = re.finditer(pattern, text_lower)
            for match in matches:
                percentage_matches.append({
                    "pattern": pattern,
                    "match": match.group(),
                    "percentage": match.group(1) if match.groups() else None
                })
        
        # Amount pattern analysis
        amount_matches = []
        for pattern in self.amount_patterns:
            matches = re.finditer(pattern, document_text)
            for match in matches:
                amount_matches.append({
                    "pattern": pattern,
                    "match": match.group(),
                    "amount": match.group(1) if match.groups() else None
                })
        
        # Payment schedule indicators
        schedule_indicators = self._find_payment_schedule_indicators(document_text)
        
        pattern_analysis = {
            "keyword_matches": found_keywords,
            "percentage_patterns": percentage_matches,
            "amount_patterns": amount_matches,
            "schedule_indicators": schedule_indicators,
            "indicators": found_keywords + [f"percentage: {p['percentage']}%" for p in percentage_matches],
            "thinking_step": step2_thinking
        }
        
        return pattern_analysis
    
    def _step3_payment_terms_extraction(self, document_text: str, pattern_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        STEP 3: Extract specific payment terms and conditions
        """
        logger.info("🔍 Step 3: Payment terms extraction")
        
        # Use MCP Sequential Thinking for terms extraction
        step3_thinking = self.mcp_service._think_step(
            thought="Extracting specific payment terms including amounts, percentages, due dates, and payment conditions",
            thought_number=3,
            total_thoughts=5,
            context={
                "keywords_found": pattern_results["keyword_matches"],
                "percentage_patterns": len(pattern_results["percentage_patterns"]),
                "amount_patterns": len(pattern_results["amount_patterns"])
            }
        )
        
        terms = {
            "advance_percentage": None,
            "advance_amount": None,
            "remaining_percentage": None,
            "remaining_amount": None,
            "due_dates": [],
            "payment_conditions": [],
            "milestones": []
        }
        
        # Extract percentage from patterns
        if pattern_results["percentage_patterns"]:
            first_percentage = pattern_results["percentage_patterns"][0]
            try:
                percentage = float(first_percentage["percentage"])
                terms["advance_percentage"] = percentage
                terms["remaining_percentage"] = 100 - percentage
            except (ValueError, TypeError):
                pass
        
        # Extract amounts
        if pattern_results["amount_patterns"]:
            for amount_match in pattern_results["amount_patterns"]:
                try:
                    amount_str = amount_match["amount"].replace(",", ".")
                    amount = float(amount_str)
                    if not terms["advance_amount"] or amount > terms["advance_amount"]:
                        terms["advance_amount"] = amount
                except (ValueError, TypeError):
                    continue
        
        # Extract due dates
        date_patterns = [
            r'(\d{1,2}[-./]\d{1,2}[-./]\d{2,4})',
            r'(\d{4}[-./]\d{1,2}[-./]\d{1,2})',
            r'do\s+(\d{1,2}[-./]\d{1,2}[-./]\d{2,4})',
            r'termin.*?(\d{1,2}[-./]\d{1,2}[-./]\d{2,4})'
        ]
        
        for pattern in date_patterns:
            matches = re.findall(pattern, document_text, re.IGNORECASE)
            terms["due_dates"].extend(matches)
        
        # Extract payment conditions
        condition_patterns = [
            r'(?:warunki?\s+płatności?|payment\s+terms?)[:\s]+(.*?)(?:\n|\.)',
            r'(?:terminy?\s+płatności?|payment\s+schedule)[:\s]+(.*?)(?:\n|\.)',
            r'(?:sposób\s+płatności?|payment\s+method)[:\s]+(.*?)(?:\n|\.)'
        ]
        
        for pattern in condition_patterns:
            matches = re.findall(pattern, document_text, re.IGNORECASE | re.DOTALL)
            terms["payment_conditions"].extend([m.strip() for m in matches])
        
        # Look for milestone indicators
        milestone_keywords = ['etap', 'milestone', 'faza', 'wykonanie', 'dostawa', 'delivery']
        for keyword in milestone_keywords:
            if keyword.lower() in document_text.lower():
                terms["milestones"].append(keyword)
        
        extraction_result = {
            "terms": terms,
            "extraction_confidence": self._calculate_extraction_confidence(terms),
            "thinking_step": step3_thinking
        }
        
        return extraction_result
    
    def _step4_risk_and_type_assessment(self, terms_result: Dict[str, Any], extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        STEP 4: Assess payment type and risk factors
        """
        logger.info("🔍 Step 4: Risk and type assessment")
        
        terms = terms_result["terms"]
        
        # Use MCP Sequential Thinking for risk assessment
        step4_thinking = self.mcp_service._think_step(
            thought="Assessing payment type (percentage/fixed/milestone) and analyzing risk factors based on amount, terms, and contractor",
            thought_number=4,
            total_thoughts=5,
            context={
                "advance_percentage": terms.get("advance_percentage"),
                "advance_amount": terms.get("advance_amount"),
                "contractor": extracted_data.get("kontrahent", ""),
                "milestones_found": len(terms.get("milestones", []))
            }
        )
        
        # Determine payment type
        payment_type = "unknown"
        if terms["milestones"]:
            payment_type = "milestone"
        elif terms["advance_percentage"]:
            payment_type = "percentage"
        elif terms["advance_amount"]:
            payment_type = "fixed_amount"
        
        # Risk assessment
        risk_factors = []
        risk_score = 0.0
        
        # Amount-based risk
        if terms["advance_amount"]:
            if terms["advance_amount"] > 50000:
                risk_factors.append("Very high amount (>50k PLN)")
                risk_score += 0.4
            elif terms["advance_amount"] > 10000:
                risk_factors.append("High amount (>10k PLN)")
                risk_score += 0.2
        
        # Percentage-based risk
        if terms["advance_percentage"]:
            if terms["advance_percentage"] > 70:
                risk_factors.append("High advance percentage (>70%)")
                risk_score += 0.3
            elif terms["advance_percentage"] > 50:
                risk_factors.append("Moderate advance percentage (>50%)")
                risk_score += 0.1
        
        # Due date risk
        if not terms["due_dates"]:
            risk_factors.append("No clear due dates specified")
            risk_score += 0.2
        
        # Milestone complexity risk
        if payment_type == "milestone":
            risk_factors.append("Complex milestone-based payment")
            risk_score += 0.1
        
        # Contractor risk (simplified)
        contractor = extracted_data.get("kontrahent", "").lower()
        if "sp. z o.o." in contractor or "s.a." in contractor:
            # Lower risk for established companies
            risk_score -= 0.1
        
        risk_level = "low"
        if risk_score > 0.6:
            risk_level = "high"
        elif risk_score > 0.3:
            risk_level = "medium"
        
        assessment_result = {
            "payment_type": payment_type,
            "risk_assessment": {
                "risk_level": risk_level,
                "risk_score": max(0.0, min(1.0, risk_score)),
                "risk_factors": risk_factors
            },
            "type_confidence": self._calculate_type_confidence(payment_type, terms),
            "thinking_step": step4_thinking
        }
        
        return assessment_result
    
    def _step5_final_classification(self, step1: Dict, step2: Dict, step3: Dict, step4: Dict) -> Dict[str, Any]:
        """
        STEP 5: Generate final classification with confidence score
        """
        logger.info("🔍 Step 5: Final classification")
        
        # Use MCP Sequential Thinking for final decision
        step5_thinking = self.mcp_service._think_step(
            thought="Synthesizing all analysis steps to determine if document contains advance payment with final confidence score",
            thought_number=5,
            total_thoughts=5,
            context={
                "keywords_found": len(step2["keyword_matches"]),
                "patterns_found": len(step2["percentage_patterns"]) + len(step2["amount_patterns"]),
                "payment_type": step4["payment_type"],
                "risk_level": step4["risk_assessment"]["risk_level"]
            }
        )
        
        # Calculate confidence based on multiple factors
        confidence_factors = {
            "keyword_confidence": min(1.0, len(step2["keyword_matches"]) * 0.3),
            "pattern_confidence": min(1.0, (len(step2["percentage_patterns"]) + len(step2["amount_patterns"])) * 0.2),
            "extraction_confidence": step3.get("extraction_confidence", 0.0),
            "type_confidence": step4.get("type_confidence", 0.0),
            "structure_confidence": 0.3 if step1["has_payment_terms"] else 0.1
        }
        
        # Weighted confidence calculation
        weights = {
            "keyword_confidence": 0.4,
            "pattern_confidence": 0.3,
            "extraction_confidence": 0.15,
            "type_confidence": 0.1,
            "structure_confidence": 0.05
        }
        
        total_confidence = sum(confidence_factors[k] * weights[k] for k in confidence_factors)
        
        # Determine if it's an advance payment
        is_advance_payment = (
            step2["keyword_matches"] and 
            (step2["percentage_patterns"] or step2["amount_patterns"]) and
            total_confidence > 0.4
        )
        
        # Generate reasoning
        reasoning_parts = []
        if step2["keyword_matches"]:
            reasoning_parts.append(f"Found advance payment keywords: {', '.join(step2['keyword_matches'][:3])}")
        if step2["percentage_patterns"]:
            reasoning_parts.append(f"Detected percentage patterns")
        if step3["terms"]["advance_amount"]:
            reasoning_parts.append(f"Extracted advance amount: {step3['terms']['advance_amount']}")
        if step4["payment_type"] != "unknown":
            reasoning_parts.append(f"Identified as {step4['payment_type']} payment")
        
        reasoning = ". ".join(reasoning_parts) if reasoning_parts else "No clear advance payment indicators found"
        
        final_result = {
            "is_advance_payment": is_advance_payment,
            "confidence": round(total_confidence, 3),
            "confidence_factors": confidence_factors,
            "reasoning": reasoning,
            "thinking_step": step5_thinking
        }
        
        return final_result
    
    # Helper methods
    def _has_header_section(self, text: str) -> bool:
        """Check if document has clear header section"""
        header_indicators = ['faktura', 'invoice', 'rachunek', 'nota', 'numer', 'data']
        first_lines = text[:200].lower()
        return any(indicator in first_lines for indicator in header_indicators)
    
    def _has_payment_terms_section(self, text: str) -> bool:
        """Check if document has payment terms section"""
        payment_terms = ['warunki płatności', 'payment terms', 'termin płatności', 'sposób płatności']
        text_lower = text.lower()
        return any(term in text_lower for term in payment_terms)
    
    def _has_amount_details(self, text: str) -> bool:
        """Check if document has detailed amount breakdown"""
        amount_keywords = ['kwota', 'suma', 'razem', 'total', 'amount', 'netto', 'brutto', 'vat']
        text_lower = text.lower()
        return sum(1 for keyword in amount_keywords if keyword in text_lower) >= 2
    
    def _detect_language(self, text: str) -> str:
        """Simple language detection"""
        polish_indicators = ['zł', 'pln', 'nip', 'regon', 'faktura', 'kwota']
        english_indicators = ['usd', '$', 'invoice', 'amount', 'total']
        
        text_lower = text.lower()
        polish_count = sum(1 for word in polish_indicators if word in text_lower)
        english_count = sum(1 for word in english_indicators if word in text_lower)
        
        if polish_count > english_count:
            return "polish"
        elif english_count > polish_count:
            return "english"
        else:
            return "mixed"
    
    def _identify_document_type(self, text: str) -> List[str]:
        """Identify document type indicators"""
        types = []
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['faktura', 'invoice']):
            types.append("invoice")
        if any(word in text_lower for word in ['proforma', 'pro forma']):
            types.append("proforma")
        if any(word in text_lower for word in ['paragon', 'receipt']):
            types.append("receipt")
        if any(word in text_lower for word in ['umowa', 'contract']):
            types.append("contract")
        
        return types
    
    def _find_payment_schedule_indicators(self, text: str) -> List[str]:
        """Find indicators of payment schedule"""
        indicators = []
        text_lower = text.lower()
        
        schedule_words = ['harmonogram', 'schedule', 'etapy', 'raty', 'installments', 'transze']
        for word in schedule_words:
            if word in text_lower:
                indicators.append(word)
        
        # Look for numbered payment steps
        if re.search(r'(1\.|pierwsza|first).*?(płatność|payment)', text_lower):
            indicators.append("numbered_payments")
        
        return indicators
    
    def _calculate_extraction_confidence(self, terms: Dict[str, Any]) -> float:
        """Calculate confidence based on extracted terms"""
        confidence = 0.0
        
        if terms["advance_percentage"]:
            confidence += 0.4
        if terms["advance_amount"]:
            confidence += 0.3
        if terms["due_dates"]:
            confidence += 0.2
        if terms["payment_conditions"]:
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def _calculate_type_confidence(self, payment_type: str, terms: Dict[str, Any]) -> float:
        """Calculate confidence in payment type classification"""
        if payment_type == "percentage" and terms["advance_percentage"]:
            return 0.9
        elif payment_type == "fixed_amount" and terms["advance_amount"]:
            return 0.8
        elif payment_type == "milestone" and terms["milestones"]:
            return 0.7
        else:
            return 0.3


# Singleton instance
_advance_payment_classifier = None

def get_advance_payment_classifier() -> AdvancePaymentClassifier:
    """Get singleton AdvancePaymentClassifier instance"""
    global _advance_payment_classifier
    if _advance_payment_classifier is None:
        _advance_payment_classifier = AdvancePaymentClassifier()
    return _advance_payment_classifier
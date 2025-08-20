#!/usr/bin/env python3
"""
Advance Payment Matching Service
Automatic matching of advance payments (zaliczki) with final invoices based on NIP
"""

import logging
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from decimal import Decimal

from services.mcp_sequential_service import get_mcp_sequential_service

logger = logging.getLogger(__name__)


class AdvancePaymentMatchingService:
    """
    Service for automatically matching advance payments with invoices
    Uses NIP-based matching and Sequential Thinking for verification
    """
    
    def __init__(self, db_path: str = "data/fakturnik.db"):
        """Initialize advance payment matching service"""
        self.db_path = db_path
        self.mcp_service = get_mcp_sequential_service()
        logger.info("🔗 AdvancePaymentMatchingService initialized")
    
    def check_advance_payment_matches(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check if new invoice matches any existing advance payments
        
        Args:
            invoice_data: New invoice data with NIP, contractor, amount
            
        Returns:
            Matching results with potential advance payments
        """
        try:
            nip = invoice_data.get('nip', '').strip()
            contractor = invoice_data.get('kontrahent', '').strip()
            amount = self._parse_amount(invoice_data.get('kwota_brutto', '0'))
            
            if not nip and not contractor:
                return {"matches": [], "total_matches": 0}
            
            logger.info(f"🔍 Checking advance payment matches for NIP: {nip}, contractor: {contractor}")
            
            # Find potential advance payments
            potential_matches = self._find_potential_matches(nip, contractor, amount)
            
            if not potential_matches:
                return {"matches": [], "total_matches": 0}
            
            # Use Sequential Thinking to validate matches
            validated_matches = self._sequential_validate_matches(
                invoice_data, potential_matches
            )
            
            result = {
                "matches": validated_matches,
                "total_matches": len(validated_matches),
                "total_advance_amount": sum(m["advance_amount"] for m in validated_matches),
                "matching_strategy": self._determine_matching_strategy(validated_matches, amount),
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"✅ Found {len(validated_matches)} advance payment matches")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error checking advance payment matches: {e}")
            return {"matches": [], "total_matches": 0, "error": str(e)}
    
    def _find_potential_matches(self, nip: str, contractor: str, amount: Decimal) -> List[Dict[str, Any]]:
        """Find potential advance payment matches by NIP and contractor"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # First try exact NIP match
                matches = []
                if nip:
                    cursor.execute("""
                        SELECT id, kontrahent, nip, kwota_brutto, data_wystawienia, typ, 
                               status_platnosci, matched_to_invoice_id, data_dodania
                        FROM faktury 
                        WHERE nip = ? 
                        AND typ LIKE '%zaliczk%' 
                        AND (matched_to_invoice_id IS NULL OR matched_to_invoice_id = 0)
                        AND kwota_brutto > 0
                        ORDER BY data_wystawienia DESC
                    """, (nip,))
                    
                    nip_matches = cursor.fetchall()
                    matches.extend(self._convert_db_rows_to_matches(nip_matches, "exact_nip"))
                
                # If no NIP matches, try contractor name similarity
                if not matches and contractor:
                    # Fuzzy contractor matching
                    cursor.execute("""
                        SELECT id, kontrahent, nip, kwota_brutto, data_wystawienia, typ,
                               status_platnosci, matched_to_invoice_id, data_dodania
                        FROM faktury 
                        WHERE kontrahent LIKE ? 
                        AND typ LIKE '%zaliczk%'
                        AND (matched_to_invoice_id IS NULL OR matched_to_invoice_id = 0)
                        AND kwota_brutto > 0
                        ORDER BY data_wystawienia DESC
                        LIMIT 10
                    """, (f"%{contractor[:20]}%",))
                    
                    contractor_matches = cursor.fetchall()
                    matches.extend(self._convert_db_rows_to_matches(contractor_matches, "contractor_similarity"))
                
                # Filter by amount proximity (within reasonable range)
                amount_filtered = []
                for match in matches:
                    match_amount = match["advance_amount"]
                    amount_ratio = match_amount / amount if amount > 0 else 0
                    
                    # Keep if advance is 10-90% of invoice amount, or very close amounts
                    if (0.1 <= amount_ratio <= 0.9) or abs(match_amount - amount) < 100:
                        match["amount_ratio"] = amount_ratio
                        amount_filtered.append(match)
                
                logger.info(f"📊 Found {len(amount_filtered)} potential matches after filtering")
                return amount_filtered[:5]  # Limit to top 5 matches
                
        except Exception as e:
            logger.error(f"❌ Error finding potential matches: {e}")
            return []
    
    def _convert_db_rows_to_matches(self, rows: List[tuple], match_type: str) -> List[Dict[str, Any]]:
        """Convert database rows to match dictionaries"""
        matches = []
        for row in rows:
            match = {
                "advance_payment_id": row[0],
                "contractor": row[1],
                "nip": row[2] or "",
                "advance_amount": self._parse_amount(row[3]),
                "payment_date": row[4],
                "document_type": row[5],
                "payment_status": row[6],
                "already_matched": bool(row[7]),
                "created_date": row[8],
                "match_type": match_type,
                "confidence": 0.8 if match_type == "exact_nip" else 0.6
            }
            matches.append(match)
        return matches
    
    def _sequential_validate_matches(self, invoice_data: Dict[str, Any], 
                                   potential_matches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Use Sequential Thinking to validate potential matches"""
        try:
            logger.info("🧠 Using Sequential Thinking to validate advance payment matches")
            
            # Prepare context for Sequential Thinking
            context = {
                "invoice_contractor": invoice_data.get('kontrahent', ''),
                "invoice_nip": invoice_data.get('nip', ''),
                "invoice_amount": float(self._parse_amount(invoice_data.get('kwota_brutto', '0'))),
                "invoice_date": invoice_data.get('data_wystawienia', ''),
                "potential_matches": len(potential_matches)
            }
            
            # Sequential analysis for each match
            validated_matches = []
            
            for i, match in enumerate(potential_matches):
                # Step: Validate this specific match
                step_result = self.mcp_service._think_step(
                    thought=f"Validating advance payment match {i+1}: contractor similarity, amount logic, and timing consistency",
                    thought_number=i+1,
                    total_thoughts=len(potential_matches),
                    context={
                        **context,
                        "match_contractor": match["contractor"],
                        "match_nip": match["nip"],
                        "match_amount": float(match["advance_amount"]),
                        "match_date": match["payment_date"],
                        "match_type": match["match_type"]
                    }
                )
                
                # Calculate match score
                match_score = self._calculate_match_score(invoice_data, match)
                
                # Only include high-confidence matches
                if match_score > 0.6:
                    match["match_score"] = match_score
                    match["sequential_validation"] = step_result
                    match["validation_reasoning"] = self._generate_match_reasoning(invoice_data, match, match_score)
                    validated_matches.append(match)
                
            # Sort by match score
            validated_matches.sort(key=lambda x: x["match_score"], reverse=True)
            
            logger.info(f"✅ Sequential validation completed: {len(validated_matches)} validated matches")
            return validated_matches
            
        except Exception as e:
            logger.error(f"❌ Error in sequential validation: {e}")
            return potential_matches  # Fallback to original matches
    
    def _calculate_match_score(self, invoice_data: Dict[str, Any], match: Dict[str, Any]) -> float:
        """Calculate match score between invoice and advance payment"""
        score = 0.0
        
        # NIP exact match (highest priority)
        invoice_nip = invoice_data.get('nip', '').strip()
        match_nip = match.get('nip', '').strip()
        if invoice_nip and match_nip and invoice_nip == match_nip:
            score += 0.5
        
        # Contractor name similarity
        invoice_contractor = invoice_data.get('kontrahent', '').lower()
        match_contractor = match.get('contractor', '').lower()
        contractor_similarity = self._calculate_string_similarity(invoice_contractor, match_contractor)
        score += contractor_similarity * 0.3
        
        # Amount logic (advance should be smaller than final invoice)
        invoice_amount = self._parse_amount(invoice_data.get('kwota_brutto', '0'))
        advance_amount = match.get('advance_amount', 0)
        if advance_amount > 0 and invoice_amount > advance_amount:
            amount_ratio = advance_amount / invoice_amount
            if 0.1 <= amount_ratio <= 0.9:  # 10-90% is reasonable advance
                score += 0.15
            elif amount_ratio < 0.1:  # Very small advance
                score += 0.05
        
        # Date proximity (advance should be before invoice)
        try:
            invoice_date = datetime.strptime(invoice_data.get('data_wystawienia', ''), '%Y-%m-%d')
            advance_date = datetime.strptime(match.get('payment_date', ''), '%Y-%m-%d')
            
            if advance_date <= invoice_date:
                days_diff = (invoice_date - advance_date).days
                if days_diff <= 90:  # Within 3 months
                    score += 0.05
        except:
            pass
        
        return min(1.0, score)
    
    def _calculate_string_similarity(self, str1: str, str2: str) -> float:
        """Calculate simple string similarity"""
        if not str1 or not str2:
            return 0.0
        
        # Simple similarity based on common words
        words1 = set(str1.lower().split())
        words2 = set(str2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        common_words = words1.intersection(words2)
        total_words = words1.union(words2)
        
        return len(common_words) / len(total_words) if total_words else 0.0
    
    def _generate_match_reasoning(self, invoice_data: Dict[str, Any], match: Dict[str, Any], score: float) -> str:
        """Generate human-readable reasoning for the match"""
        reasons = []
        
        invoice_nip = invoice_data.get('nip', '').strip()
        match_nip = match.get('nip', '').strip()
        
        if invoice_nip and match_nip and invoice_nip == match_nip:
            reasons.append("Dokładne dopasowanie NIP")
        
        contractor_sim = self._calculate_string_similarity(
            invoice_data.get('kontrahent', ''),
            match.get('contractor', '')
        )
        if contractor_sim > 0.5:
            reasons.append(f"Podobny kontrahent ({contractor_sim:.0%})")
        
        invoice_amount = self._parse_amount(invoice_data.get('kwota_brutto', '0'))
        advance_amount = match.get('advance_amount', 0)
        if advance_amount > 0 and invoice_amount > advance_amount:
            ratio = advance_amount / invoice_amount
            reasons.append(f"Zaliczka {ratio:.0%} faktury")
        
        if score > 0.8:
            confidence = "Bardzo wysoka"
        elif score > 0.6:
            confidence = "Wysoka"
        else:
            confidence = "Średnia"
        
        return f"{confidence} zgodność: {', '.join(reasons)}"
    
    def _determine_matching_strategy(self, matches: List[Dict[str, Any]], invoice_amount: Decimal) -> str:
        """Determine the best matching strategy"""
        if not matches:
            return "no_matches"
        
        total_advance = sum(m["advance_amount"] for m in matches)
        
        if len(matches) == 1:
            if abs(matches[0]["advance_amount"] - invoice_amount) < 10:
                return "exact_amount_match"
            else:
                return "single_partial_match"
        else:
            if abs(total_advance - invoice_amount) < 10:
                return "multiple_exact_match"
            else:
                return "multiple_partial_match"
    
    def mark_advance_payment_as_matched(self, advance_payment_id: int, invoice_id: int) -> bool:
        """Mark advance payment as matched to specific invoice"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE faktury 
                    SET matched_to_invoice_id = ?, 
                        status_platnosci = 'rozliczony',
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ? AND typ LIKE '%zaliczk%'
                """, (invoice_id, advance_payment_id))
                
                if cursor.rowcount > 0:
                    conn.commit()
                    logger.info(f"✅ Advance payment {advance_payment_id} matched to invoice {invoice_id}")
                    return True
                else:
                    logger.warning(f"⚠️ No advance payment found with ID {advance_payment_id}")
                    return False
                    
        except Exception as e:
            logger.error(f"❌ Error marking advance payment as matched: {e}")
            return False
    
    def get_unmatched_advance_payments(self) -> List[Dict[str, Any]]:
        """Get all unmatched advance payments"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, kontrahent, nip, kwota_brutto, data_wystawienia, typ, data_dodania
                    FROM invoices 
                    WHERE typ LIKE '%zaliczk%' 
                    AND (matched_to_invoice_id IS NULL OR matched_to_invoice_id = 0)
                    AND kwota_brutto > 0
                    ORDER BY data_wystawienia DESC
                """)
                
                rows = cursor.fetchall()
                unmatched = []
                
                for row in rows:
                    unmatched.append({
                        "id": row[0],
                        "contractor": row[1],
                        "nip": row[2] or "",
                        "amount": float(self._parse_amount(row[3])),
                        "payment_date": row[4],
                        "document_type": row[5],
                        "created_date": row[6],
                        "status": "unmatched",
                        "days_outstanding": self._calculate_days_outstanding(row[4])
                    })
                
                logger.info(f"📊 Found {len(unmatched)} unmatched advance payments")
                return unmatched
                
        except Exception as e:
            logger.error(f"❌ Error getting unmatched advance payments: {e}")
            return []
    
    def _calculate_days_outstanding(self, payment_date: str) -> int:
        """Calculate days since payment was made"""
        try:
            pay_date = datetime.strptime(payment_date, '%Y-%m-%d')
            return (datetime.now() - pay_date).days
        except:
            return 0
    
    def _parse_amount(self, amount_str: str) -> Decimal:
        """Parse amount string to Decimal"""
        if not amount_str:
            return Decimal('0')
        
        # Handle different number formats
        amount_str = str(amount_str).replace(',', '.').replace(' ', '').strip()
        
        try:
            return Decimal(amount_str)
        except:
            return Decimal('0')


# Singleton instance
_advance_payment_matching_service = None

def get_advance_payment_matching_service() -> AdvancePaymentMatchingService:
    """Get singleton AdvancePaymentMatchingService instance"""
    global _advance_payment_matching_service
    if _advance_payment_matching_service is None:
        _advance_payment_matching_service = AdvancePaymentMatchingService()
    return _advance_payment_matching_service
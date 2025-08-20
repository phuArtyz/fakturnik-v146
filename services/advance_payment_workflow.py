#!/usr/bin/env python3
"""
Advance Payment Workflow Integration
Complete integration of advance payment detection and matching into the main workflow
"""

import logging
import json
from datetime import datetime
from typing import Dict, Any, List, Optional

from services.advance_payment_matching_service import get_advance_payment_matching_service
from services.advance_payment_classifier import get_advance_payment_classifier
from services.database_service import DatabaseService

logger = logging.getLogger(__name__)


class AdvancePaymentWorkflow:
    """
    Main workflow integration for advance payments
    Handles both auto-detection and bidirectional matching
    """
    
    def __init__(self):
        """Initialize advance payment workflow"""
        self.matching_service = get_advance_payment_matching_service()
        self.classifier = get_advance_payment_classifier()
        self.db_service = DatabaseService()
        logger.info("🔗 AdvancePaymentWorkflow initialized")
    
    def process_new_invoice(self, invoice_data: Dict[str, Any], document_text: str = "") -> Dict[str, Any]:
        """
        Process new invoice and check for advance payment connections
        
        Args:
            invoice_data: New invoice data
            document_text: Raw document text for classification
            
        Returns:
            Processing result with potential matches and actions
        """
        try:
            logger.info(f"🧾 Processing new invoice for advance payment matching: {invoice_data.get('kontrahent', 'Unknown')}")
            
            result = {
                "invoice_data": invoice_data,
                "is_advance_payment": False,
                "advance_payment_matches": [],
                "requires_user_action": False,
                "suggested_actions": [],
                "processing_notes": []
            }
            
            # Step 1: Check if this invoice IS an advance payment
            if document_text:
                classification = self.classifier.sequential_classify_document(document_text, {}, invoice_data)
                
                if classification.is_advance_payment and classification.confidence > 0.6:
                    result["is_advance_payment"] = True
                    result["classification"] = {
                        "payment_type": classification.payment_type,
                        "confidence": classification.confidence,
                        "reasoning": classification.reasoning
                    }
                    result["processing_notes"].append("📋 Document classified as advance payment")
                    
                    # For advance payments, look for matching final invoices
                    final_invoice_matches = self._find_matching_final_invoices(invoice_data)
                    if final_invoice_matches:
                        result["final_invoice_matches"] = final_invoice_matches
                        result["requires_user_action"] = True
                        result["suggested_actions"].append("review_final_invoice_match")
            
            # Step 2: Check if this invoice matches existing advance payments
            advance_matches = self.matching_service.check_advance_payment_matches(invoice_data)
            
            if advance_matches["total_matches"] > 0:
                result["advance_payment_matches"] = advance_matches["matches"]
                result["requires_user_action"] = True
                result["suggested_actions"].append("review_advance_payment_match")
                result["processing_notes"].append(f"💰 Found {advance_matches['total_matches']} potential advance payment matches")
                
                # Calculate if this could zero out the invoice
                total_advance_amount = advance_matches.get("total_advance_amount", 0)
                invoice_amount = float(invoice_data.get('kwota_brutto', '0').replace(',', '.').replace(' ', ''))
                
                if abs(total_advance_amount - invoice_amount) < 10:  # Within 10 PLN
                    result["can_zero_invoice"] = True
                    result["suggested_actions"].append("zero_invoice_with_advance")
                    result["processing_notes"].append("💡 Advance payments can fully cover this invoice")
            
            # Step 3: Generate user-friendly summary
            result["user_summary"] = self._generate_user_summary(result)
            
            logger.info(f"✅ Invoice processing completed: {len(result.get('suggested_actions', []))} actions suggested")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error processing invoice for advance payments: {e}")
            return {
                "invoice_data": invoice_data,
                "error": str(e),
                "requires_user_action": False
            }
    
    def _find_matching_final_invoices(self, advance_payment_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find potential final invoices that could match this advance payment"""
        try:
            nip = advance_payment_data.get('nip', '').strip()
            contractor = advance_payment_data.get('kontrahent', '').strip()
            
            if not nip and not contractor:
                return []
            
            # Look for invoices from same contractor that are NOT advance payments
            with self.db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                query = """
                    SELECT id, kontrahent, nip, kwota_brutto, data_wystawienia, typ, numer_faktury
                    FROM faktury 
                    WHERE (nip = ? OR kontrahent LIKE ?)
                    AND typ NOT LIKE '%zaliczk%'
                    AND matched_to_invoice_id IS NULL
                    AND kwota_brutto > ?
                    ORDER BY data_wystawienia DESC
                    LIMIT 10
                """
                
                advance_amount = float(advance_payment_data.get('kwota_brutto', '0').replace(',', '.').replace(' ', ''))
                
                cursor.execute(query, (nip, f"%{contractor[:20]}%", advance_amount * 0.5))  # Final invoice should be larger
                
                rows = cursor.fetchall()
                matches = []
                
                for row in rows:
                    match = {
                        "invoice_id": row[0],
                        "contractor": row[1],
                        "nip": row[2] or "",
                        "amount": float(str(row[3]).replace(',', '.').replace(' ', '')),
                        "date": row[4],
                        "document_type": row[5],
                        "invoice_number": row[6],
                        "match_confidence": 0.8 if row[2] == nip else 0.6
                    }
                    matches.append(match)
                
                return matches
                
        except Exception as e:
            logger.error(f"❌ Error finding matching final invoices: {e}")
            return []
    
    def execute_advance_payment_matching(self, action_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute user-confirmed advance payment matching
        
        Args:
            action_data: User action with selected matches and decisions
            
        Returns:
            Execution result
        """
        try:
            action_type = action_data.get('action_type')
            logger.info(f"🔧 Executing advance payment action: {action_type}")
            
            if action_type == "match_advance_to_invoice":
                return self._match_advance_to_invoice(action_data)
            elif action_type == "zero_invoice_with_advance":
                return self._zero_invoice_with_advance(action_data)
            elif action_type == "mark_as_standalone":
                return self._mark_as_standalone(action_data)
            else:
                return {"success": False, "error": f"Unknown action type: {action_type}"}
                
        except Exception as e:
            logger.error(f"❌ Error executing advance payment matching: {e}")
            return {"success": False, "error": str(e)}
    
    def _match_advance_to_invoice(self, action_data: Dict[str, Any]) -> Dict[str, Any]:
        """Match advance payment to final invoice"""
        advance_id = action_data.get('advance_payment_id')
        invoice_id = action_data.get('invoice_id')
        user_note = action_data.get('note', '')
        
        try:
            with self.db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                # Update advance payment
                cursor.execute("""
                    UPDATE faktury 
                    SET matched_to_invoice_id = ?,
                        advance_payment_note = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (invoice_id, f"Rozliczono z fakturą ID {invoice_id}. {user_note}".strip(), advance_id))
                
                # Update final invoice to show it has advance payment
                cursor.execute("""
                    UPDATE faktury 
                    SET advance_payment_note = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (f"Zaliczka ID {advance_id} odliczona. {user_note}".strip(), invoice_id))
                
                conn.commit()
                
                logger.info(f"✅ Matched advance payment {advance_id} to invoice {invoice_id}")
                return {
                    "success": True,
                    "message": f"Advance payment {advance_id} matched to invoice {invoice_id}",
                    "advance_id": advance_id,
                    "invoice_id": invoice_id
                }
                
        except Exception as e:
            logger.error(f"❌ Error matching advance to invoice: {e}")
            return {"success": False, "error": str(e)}
    
    def _zero_invoice_with_advance(self, action_data: Dict[str, Any]) -> Dict[str, Any]:
        """Zero out invoice amount using advance payments"""
        invoice_id = action_data.get('invoice_id')
        advance_payments = action_data.get('advance_payments', [])
        user_note = action_data.get('note', '')
        
        try:
            with self.db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                # Calculate total advance amount
                total_advance = sum(float(ap.get('amount', 0)) for ap in advance_payments)
                
                # Update main invoice
                advance_note = f"Faktura pokryta zaliczkami (łącznie {total_advance:.2f} PLN). {user_note}".strip()
                cursor.execute("""
                    UPDATE faktury 
                    SET is_replaced_by_advance = 1,
                        advance_payment_note = ?,
                        status_platnosci = 'rozliczony',
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (advance_note, invoice_id))
                
                # Update each advance payment
                for advance in advance_payments:
                    advance_id = advance.get('id')
                    cursor.execute("""
                        UPDATE faktury 
                        SET matched_to_invoice_id = ?,
                            advance_payment_note = ?,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (invoice_id, f"Rozliczono z fakturą ID {invoice_id}", advance_id))
                
                conn.commit()
                
                logger.info(f"✅ Zeroed invoice {invoice_id} with {len(advance_payments)} advance payments")
                return {
                    "success": True,
                    "message": f"Invoice {invoice_id} zeroed with advance payments totaling {total_advance:.2f} PLN",
                    "invoice_id": invoice_id,
                    "total_advance_amount": total_advance
                }
                
        except Exception as e:
            logger.error(f"❌ Error zeroing invoice with advance: {e}")
            return {"success": False, "error": str(e)}
    
    def _mark_as_standalone(self, action_data: Dict[str, Any]) -> Dict[str, Any]:
        """Mark invoice as standalone (no advance payment connection)"""
        invoice_id = action_data.get('invoice_id')
        user_note = action_data.get('note', 'Confirmed as standalone invoice')
        
        try:
            with self.db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    UPDATE faktury 
                    SET advance_payment_note = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (f"Standalone invoice: {user_note}", invoice_id))
                
                conn.commit()
                
                logger.info(f"✅ Marked invoice {invoice_id} as standalone")
                return {
                    "success": True,
                    "message": f"Invoice {invoice_id} marked as standalone",
                    "invoice_id": invoice_id
                }
                
        except Exception as e:
            logger.error(f"❌ Error marking as standalone: {e}")
            return {"success": False, "error": str(e)}
    
    def _generate_user_summary(self, result: Dict[str, Any]) -> str:
        """Generate user-friendly summary of processing results"""
        summary_parts = []
        
        if result.get("is_advance_payment"):
            summary_parts.append("📋 This document is an advance payment")
            
        if result.get("advance_payment_matches"):
            count = len(result["advance_payment_matches"])
            summary_parts.append(f"💰 Found {count} matching advance payment{'s' if count > 1 else ''}")
            
        if result.get("can_zero_invoice"):
            summary_parts.append("💡 Advance payments can fully cover this invoice")
            
        if result.get("final_invoice_matches"):
            count = len(result["final_invoice_matches"])
            summary_parts.append(f"🔗 Found {count} potential final invoice{'s' if count > 1 else ''} to match")
        
        if not summary_parts:
            summary_parts.append("✅ No advance payment connections found")
        
        return " | ".join(summary_parts)
    
    def get_advance_payment_dashboard_data(self) -> Dict[str, Any]:
        """Get dashboard data for advance payment management"""
        try:
            with self.db_service.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get unmatched advance payments
                cursor.execute("""
                    SELECT COUNT(*), SUM(kwota_brutto)
                    FROM faktury 
                    WHERE typ LIKE '%zaliczk%' 
                    AND matched_to_invoice_id IS NULL
                    AND deleted_at IS NULL
                """)
                unmatched_row = cursor.fetchone()
                unmatched_count = unmatched_row[0] or 0
                unmatched_amount = float(unmatched_row[1] or 0)
                
                # Get invoices zeroed by advance payments
                cursor.execute("""
                    SELECT COUNT(*), SUM(kwota_brutto)
                    FROM faktury 
                    WHERE is_replaced_by_advance = 1
                    AND deleted_at IS NULL
                """)
                zeroed_row = cursor.fetchone()
                zeroed_count = zeroed_row[0] or 0
                zeroed_amount = float(zeroed_row[1] or 0)
                
                # Get recent matches
                cursor.execute("""
                    SELECT id, kontrahent, kwota_brutto, data_wystawienia, advance_payment_note
                    FROM faktury 
                    WHERE advance_payment_note IS NOT NULL
                    AND deleted_at IS NULL
                    ORDER BY updated_at DESC
                    LIMIT 10
                """)
                recent_matches = []
                for row in cursor.fetchall():
                    recent_matches.append({
                        "id": row[0],
                        "contractor": row[1],
                        "amount": float(str(row[2]).replace(',', '.').replace(' ', '')),
                        "date": row[3],
                        "note": row[4]
                    })
                
                dashboard = {
                    "unmatched_advance_payments": {
                        "count": unmatched_count,
                        "total_amount": unmatched_amount
                    },
                    "zeroed_invoices": {
                        "count": zeroed_count,
                        "total_amount": zeroed_amount
                    },
                    "recent_matches": recent_matches,
                    "generated_at": datetime.now().isoformat()
                }
                
                logger.info(f"📊 Generated advance payment dashboard: {unmatched_count} unmatched, {zeroed_count} zeroed")
                return dashboard
                
        except Exception as e:
            logger.error(f"❌ Error generating dashboard data: {e}")
            return {}


# Singleton instance
_advance_payment_workflow = None

def get_advance_payment_workflow() -> AdvancePaymentWorkflow:
    """Get singleton AdvancePaymentWorkflow instance"""
    global _advance_payment_workflow
    if _advance_payment_workflow is None:
        _advance_payment_workflow = AdvancePaymentWorkflow()
    return _advance_payment_workflow
#!/usr/bin/env python3
"""
Cost Allocation Service - Alokacja kosztów do podmiotów ajentów
Artyz Billing System v2.0
Created: 2025-08-15
"""

import sqlite3
import json
import logging
from datetime import datetime
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)

@dataclass
class CostAllocation:
    """Cost allocation data class"""
    id: Optional[int] = None
    invoice_id: int = 0
    invoice_amount: float = 0.0
    category_name: str = ""
    category_multiplier: float = 1.0
    category_billing_type: str = ""
    business_entity_id: int = 0
    location_id: int = 0
    allocated_amount: float = 0.0
    base_amount: float = 0.0
    multiplied_amount: float = 0.0
    allocation_percentage: float = 0.0
    allocation_method: str = "room_based"
    allocation_notes: str = ""
    period_code: str = ""
    created_at: Optional[str] = None
    allocated_by: str = "system"

class CostAllocationService:
    """Service for allocating invoice costs to business entities based on room usage"""
    
    def __init__(self, db_path: str = "data/fakturnik.db"):
        self.db_path = db_path
        logger.info("💰 Cost Allocation Service initialized")
    
    def get_connection(self) -> sqlite3.Connection:
        """Get database connection with foreign keys enabled"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        return conn
    
    # ============================================================================
    # COST ALLOCATION ENGINE
    # ============================================================================
    
    def allocate_invoice_costs(self, invoice_id: int, period_code: str, allocated_by: str = "system") -> Tuple[bool, str, Dict[str, Any]]:
        """
        Allocate costs from single invoice to all relevant business entities
        
        Algorithm:
        1. Get invoice details (amount, category, location)
        2. Check if category is billable (billing_type = 'Ajent')
        3. Apply category multiplier
        4. Find all business entities assigned to the invoice location
        5. Calculate proportional allocation based on room usage
        6. Create allocation records
        
        Returns:
            (success, message, allocation_details)
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get invoice details
            cursor.execute("""
                SELECT f.id, f.kwota_brutto, f.kategoria, f.lokal,
                       c.name as category_name, c.multiplier, c.billing_type
                FROM faktury f
                LEFT JOIN categories c ON f.kategoria = c.name
                WHERE f.id = ?
            """, (invoice_id,))
            
            invoice_row = cursor.fetchone()
            if not invoice_row:
                return False, f"Faktura {invoice_id} nie istnieje", {}
            
            invoice_amount = float(invoice_row['kwota_brutto'] or 0)
            category_name = invoice_row['kategoria'] or ""
            location_name = invoice_row['lokal'] or ""
            category_multiplier = float(invoice_row['multiplier'] or 1.0)
            billing_type = invoice_row['billing_type'] or "Brak"
            
            # Check if category is billable
            if billing_type != 'Ajent':
                logger.info(f"⏭️ Skipping invoice {invoice_id}: category '{category_name}' has billing_type='{billing_type}' (not 'Ajent')")
                return True, f"Faktura pominięta: kategoria '{category_name}' nie jest bilansowana z ajentami", {
                    'skipped': True,
                    'reason': f"billing_type = '{billing_type}'"
                }
            
            if invoice_amount <= 0:
                return False, f"Faktura {invoice_id}: nieprawidłowa kwota {invoice_amount}", {}
            
            # Find matching location
            cursor.execute("SELECT id FROM locations_enhanced WHERE name = ? AND active = 1", (location_name,))
            location_row = cursor.fetchone()
            if not location_row:
                return False, f"Faktura {invoice_id}: nie znaleziono aktywnego lokalu '{location_name}'", {}
            
            location_id = location_row['id']
            
            # Get all business entities assigned to this location
            cursor.execute("""
                SELECT fla.business_entity_id, fla.rooms_used, fla.assignment_percentage,
                       be.name as entity_name, be.external_id,
                       a.first_name, a.last_name
                FROM firm_location_assignments fla
                JOIN business_entities be ON fla.business_entity_id = be.id
                JOIN agents a ON be.agent_id = a.id
                WHERE fla.location_id = ? AND fla.end_date IS NULL AND be.active = 1
                ORDER BY be.name
            """, (location_id,))
            
            assignments = cursor.fetchall()
            if not assignments:
                return False, f"Brak aktywnych podmiotów przypisanych do lokalu '{location_name}'", {}
            
            # Calculate multiplied amount
            multiplied_amount = invoice_amount * category_multiplier
            
            # Prepare allocations
            allocations = []
            total_allocated = 0.0
            
            for assignment in assignments:
                business_entity_id = assignment['business_entity_id']
                entity_name = assignment['entity_name']
                external_id = assignment['external_id']
                agent_name = f"{assignment['first_name']} {assignment['last_name']}"
                percentage = float(assignment['assignment_percentage'])
                rooms_used = float(assignment['rooms_used'])
                
                # Calculate allocated amount
                allocated_amount = multiplied_amount * (percentage / 100.0)
                
                allocation = CostAllocation(
                    invoice_id=invoice_id,
                    invoice_amount=invoice_amount,
                    category_name=category_name,
                    category_multiplier=category_multiplier,
                    category_billing_type=billing_type,
                    business_entity_id=business_entity_id,
                    location_id=location_id,
                    allocated_amount=allocated_amount,
                    base_amount=invoice_amount,
                    multiplied_amount=multiplied_amount,
                    allocation_percentage=percentage,
                    allocation_method="room_based",
                    allocation_notes=f"Auto-allocated based on {rooms_used} rooms usage ({percentage:.1f}%)",
                    period_code=period_code,
                    allocated_by=allocated_by
                )
                
                allocations.append({
                    'allocation': allocation,
                    'entity_name': entity_name,
                    'external_id': external_id,
                    'agent_name': agent_name,
                    'rooms_used': rooms_used
                })
                
                total_allocated += allocated_amount
            
            # Validate total allocation (should equal multiplied amount)
            if abs(total_allocated - multiplied_amount) > 0.01:
                logger.warning(f"⚠️ Allocation mismatch: total={total_allocated:.2f}, expected={multiplied_amount:.2f}")
            
            # Save allocations to database
            allocation_ids = []
            for item in allocations:
                allocation = item['allocation']
                
                cursor.execute("""
                    INSERT INTO cost_allocations_enhanced 
                    (invoice_id, invoice_amount, category_name, category_multiplier, category_billing_type,
                     business_entity_id, location_id, allocated_amount, base_amount, multiplied_amount,
                     allocation_percentage, allocation_method, allocation_notes, period_code, allocated_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    allocation.invoice_id, allocation.invoice_amount, allocation.category_name,
                    allocation.category_multiplier, allocation.category_billing_type,
                    allocation.business_entity_id, allocation.location_id,
                    allocation.allocated_amount, allocation.base_amount, allocation.multiplied_amount,
                    allocation.allocation_percentage, allocation.allocation_method,
                    allocation.allocation_notes, allocation.period_code, allocation.allocated_by
                ))
                
                allocation_ids.append(cursor.lastrowid)
            
            conn.commit()
            conn.close()
            
            # Prepare result
            result = {
                'invoice_id': invoice_id,
                'invoice_amount': invoice_amount,
                'category_name': category_name,
                'category_multiplier': category_multiplier,
                'billing_type': billing_type,
                'location_name': location_name,
                'multiplied_amount': multiplied_amount,
                'total_allocated': total_allocated,
                'allocations_count': len(allocations),
                'allocation_ids': allocation_ids,
                'allocations': [
                    {
                        'entity_name': item['entity_name'],
                        'external_id': item['external_id'],
                        'agent_name': item['agent_name'],
                        'rooms_used': item['rooms_used'],
                        'percentage': item['allocation'].allocation_percentage,
                        'allocated_amount': item['allocation'].allocated_amount
                    }
                    for item in allocations
                ]
            }
            
            logger.info(f"✅ Allocated invoice {invoice_id} ({category_name}): {invoice_amount:.2f} zł × {category_multiplier} = {multiplied_amount:.2f} zł → {len(allocations)} entities")
            
            return True, f"Zalokowano fakturę {invoice_id}: {multiplied_amount:.2f} zł do {len(allocations)} podmiotów", result
            
        except Exception as e:
            logger.error(f"❌ Error allocating invoice {invoice_id}: {e}")
            return False, f"Błąd alokacji faktury {invoice_id}: {str(e)}", {}
    
    def allocate_period_costs(self, period_code: str, allocated_by: str = "system") -> Tuple[bool, str, Dict[str, Any]]:
        """
        Allocate all unallocated invoices for a period
        
        Returns:
            (success, message, batch_allocation_details)
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get all invoices from period that are not yet allocated and have billable categories
            cursor.execute("""
                SELECT DISTINCT f.id, f.kwota_brutto, f.kategoria, f.lokal, f.data_dodania,
                       c.billing_type
                FROM faktury f
                LEFT JOIN categories c ON f.kategoria = c.name
                LEFT JOIN cost_allocations_enhanced ca ON f.id = ca.invoice_id
                WHERE ca.id IS NULL 
                  AND c.billing_type = 'Ajent'
                  AND f.kwota_brutto > 0
                ORDER BY f.data_dodania, f.id
            """)
            
            unallocated_invoices = cursor.fetchall()
            conn.close()
            
            if not unallocated_invoices:
                return True, f"Brak niezalokowanych faktur z kategoriami typu 'Ajent' w okresie {period_code}", {
                    'period_code': period_code,
                    'processed_invoices': 0,
                    'successful_allocations': 0,
                    'failed_allocations': 0,
                    'skipped_allocations': 0,
                    'total_amount': 0.0,
                    'results': []
                }
            
            # Process each invoice
            results = []
            successful = 0
            failed = 0
            skipped = 0
            total_amount = 0.0
            
            for invoice in unallocated_invoices:
                invoice_id = invoice['id']
                invoice_amount = float(invoice['kwota_brutto'])
                
                success, message, details = self.allocate_invoice_costs(invoice_id, period_code, allocated_by)
                
                result_item = {
                    'invoice_id': invoice_id,
                    'invoice_amount': invoice_amount,
                    'category': invoice['kategoria'],
                    'location': invoice['lokal'],
                    'date': invoice['data_dodania'],
                    'success': success,
                    'message': message,
                    'details': details
                }
                
                if success:
                    if details.get('skipped', False):
                        skipped += 1
                        result_item['status'] = 'skipped'
                    else:
                        successful += 1
                        total_amount += details.get('multiplied_amount', 0)
                        result_item['status'] = 'allocated'
                else:
                    failed += 1
                    result_item['status'] = 'failed'
                
                results.append(result_item)
            
            batch_result = {
                'period_code': period_code,
                'processed_invoices': len(unallocated_invoices),
                'successful_allocations': successful,
                'failed_allocations': failed,
                'skipped_allocations': skipped,
                'total_amount': total_amount,
                'results': results
            }
            
            if failed > 0:
                return False, f"Alokacja częściowo nieudana: {successful} OK, {failed} błędów, {skipped} pominięto", batch_result
            else:
                return True, f"Zalokowano {successful} faktur, pominięto {skipped} (łącznie {total_amount:.2f} zł)", batch_result
            
        except Exception as e:
            logger.error(f"❌ Error allocating period costs {period_code}: {e}")
            return False, f"Błąd alokacji kosztów okresu {period_code}: {str(e)}", {}
    
    # ============================================================================
    # ALLOCATION QUERIES
    # ============================================================================
    
    def get_entity_allocations(self, entity_id: int, period_code: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get all cost allocations for business entity"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            query = """
                SELECT ca.*, f.numer_faktury, f.data_dodania, f.kontrahent,
                       le.name as location_name, le.city
                FROM cost_allocations_enhanced ca
                JOIN faktury f ON ca.invoice_id = f.id
                JOIN locations_enhanced le ON ca.location_id = le.id
                WHERE ca.business_entity_id = ?
            """
            params = [entity_id]
            
            if period_code:
                query += " AND ca.period_code = ?"
                params.append(period_code)
            
            query += " ORDER BY f.data_dodania DESC, ca.created_at DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            allocations = []
            for row in rows:
                allocations.append({
                    'allocation_id': row['id'],
                    'invoice_id': row['invoice_id'],
                    'invoice_number': row['numer_faktury'] or "",
                    'invoice_date': row['data_dodania'],
                    'contractor': row['kontrahent'] or "",
                    'location_name': row['location_name'],
                    'city': row['city'] or "",
                    'category_name': row['category_name'],
                    'category_multiplier': row['category_multiplier'],
                    'base_amount': row['base_amount'],
                    'multiplied_amount': row['multiplied_amount'],
                    'allocation_percentage': row['allocation_percentage'],
                    'allocated_amount': row['allocated_amount'],
                    'allocation_method': row['allocation_method'],
                    'period_code': row['period_code'],
                    'created_at': row['created_at'],
                    'notes': row['allocation_notes'] or ""
                })
            
            return allocations
            
        except Exception as e:
            logger.error(f"❌ Error getting entity allocations {entity_id}: {e}")
            return []
    
    def get_period_allocations_summary(self, period_code: str) -> Dict[str, Any]:
        """Get summary of all allocations for period"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Overall summary
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_allocations,
                    COUNT(DISTINCT ca.invoice_id) as unique_invoices,
                    COUNT(DISTINCT ca.business_entity_id) as unique_entities,
                    COUNT(DISTINCT ca.location_id) as unique_locations,
                    SUM(ca.base_amount) as total_base_amount,
                    SUM(ca.allocated_amount) as total_allocated_amount,
                    AVG(ca.category_multiplier) as avg_multiplier
                FROM cost_allocations_enhanced ca
                WHERE ca.period_code = ?
            """, (period_code,))
            
            summary_row = cursor.fetchone()
            
            # Category breakdown
            cursor.execute("""
                SELECT 
                    ca.category_name,
                    ca.category_multiplier,
                    COUNT(*) as allocation_count,
                    SUM(ca.base_amount) as total_base,
                    SUM(ca.allocated_amount) as total_allocated
                FROM cost_allocations_enhanced ca
                WHERE ca.period_code = ?
                GROUP BY ca.category_name, ca.category_multiplier
                ORDER BY total_allocated DESC
            """, (period_code,))
            
            category_breakdown = cursor.fetchall()
            
            # Entity breakdown
            cursor.execute("""
                SELECT 
                    be.name as entity_name,
                    be.external_id,
                    (a.first_name || ' ' || a.last_name) as agent_name,
                    COUNT(ca.id) as allocation_count,
                    SUM(ca.allocated_amount) as total_allocated
                FROM cost_allocations_enhanced ca
                JOIN business_entities be ON ca.business_entity_id = be.id
                JOIN agents a ON be.agent_id = a.id
                WHERE ca.period_code = ?
                GROUP BY be.id
                ORDER BY total_allocated DESC
            """, (period_code,))
            
            entity_breakdown = cursor.fetchall()
            
            conn.close()
            
            return {
                'period_code': period_code,
                'summary': {
                    'total_allocations': summary_row['total_allocations'] or 0,
                    'unique_invoices': summary_row['unique_invoices'] or 0,
                    'unique_entities': summary_row['unique_entities'] or 0,
                    'unique_locations': summary_row['unique_locations'] or 0,
                    'total_base_amount': float(summary_row['total_base_amount'] or 0),
                    'total_allocated_amount': float(summary_row['total_allocated_amount'] or 0),
                    'avg_multiplier': float(summary_row['avg_multiplier'] or 1.0)
                },
                'category_breakdown': [
                    {
                        'category_name': row['category_name'],
                        'multiplier': row['category_multiplier'],
                        'allocation_count': row['allocation_count'],
                        'total_base': float(row['total_base']),
                        'total_allocated': float(row['total_allocated'])
                    }
                    for row in category_breakdown
                ],
                'entity_breakdown': [
                    {
                        'entity_name': row['entity_name'],
                        'external_id': row['external_id'],
                        'agent_name': row['agent_name'],
                        'allocation_count': row['allocation_count'],
                        'total_allocated': float(row['total_allocated'])
                    }
                    for row in entity_breakdown
                ]
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting period allocation summary {period_code}: {e}")
            return {'period_code': period_code, 'error': str(e)}
    
    # ============================================================================
    # UTILITY METHODS
    # ============================================================================
    
    def delete_allocation(self, allocation_id: int) -> Tuple[bool, str]:
        """Delete cost allocation"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Get allocation info before deletion
            cursor.execute("""
                SELECT ca.invoice_id, ca.allocated_amount, ca.category_name,
                       be.name as entity_name
                FROM cost_allocations_enhanced ca
                JOIN business_entities be ON ca.business_entity_id = be.id
                WHERE ca.id = ?
            """, (allocation_id,))
            
            row = cursor.fetchone()
            if not row:
                return False, "Alokacja nie istnieje"
            
            # Delete allocation
            cursor.execute("DELETE FROM cost_allocations_enhanced WHERE id = ?", (allocation_id,))
            
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Deleted cost allocation {allocation_id}: {row['entity_name']} - {row['allocated_amount']:.2f} zł")
            return True, f"Usunięto alokację: {row['entity_name']} ({row['allocated_amount']:.2f} zł)"
            
        except Exception as e:
            logger.error(f"❌ Error deleting allocation {allocation_id}: {e}")
            return False, f"Błąd usuwania alokacji: {str(e)}"
    
    def clear_period_allocations(self, period_code: str) -> Tuple[bool, str]:
        """Clear all allocations for period (for recalculation)"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Count existing allocations
            cursor.execute("SELECT COUNT(*) as count FROM cost_allocations_enhanced WHERE period_code = ?", (period_code,))
            count = cursor.fetchone()['count']
            
            if count == 0:
                return True, f"Brak alokacji do usunięcia w okresie {period_code}"
            
            # Delete all allocations for period
            cursor.execute("DELETE FROM cost_allocations_enhanced WHERE period_code = ?", (period_code,))
            
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Cleared {count} cost allocations for period {period_code}")
            return True, f"Usunięto {count} alokacji z okresu {period_code}"
            
        except Exception as e:
            logger.error(f"❌ Error clearing period allocations {period_code}: {e}")
            return False, f"Błąd usuwania alokacji okresu {period_code}: {str(e)}"

# ============================================================================
# SERVICE INSTANCE
# ============================================================================

_cost_allocation_service = None

def get_cost_allocation_service() -> CostAllocationService:
    """Get singleton instance of Cost Allocation Service"""
    global _cost_allocation_service
    if _cost_allocation_service is None:
        _cost_allocation_service = CostAllocationService()
    return _cost_allocation_service
#!/usr/bin/env python3
"""
Order Management Service - Sequential Thinking Enhanced
System zarządzania zamówieniami z integracją MCP Sequential Thinking
"""

import logging
import json
import sqlite3
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
from services.mcp_sequential_service import get_mcp_sequential_service

logger = logging.getLogger(__name__)


@dataclass
class Order:
    """Order data structure"""
    order_id: str
    supplier: str
    order_date: str
    expected_delivery: str
    total_amount: float
    status: str  # 'pending', 'delivered', 'invoiced', 'completed', 'cancelled'
    items: List[Dict[str, Any]]
    invoice_ids: List[str] = None
    created_at: str = None
    updated_at: str = None


class OrderManagementService:
    """
    System zarządzania zamówieniami z Sequential Thinking
    Provides intelligent order-invoice matching and tracking
    """
    
    def __init__(self, db_path: str = "data/fakturnik.db"):
        """Initialize Order Management Service"""
        self.db_path = db_path
        self.mcp_service = get_mcp_sequential_service()
        self._create_orders_table()
        
    def _create_orders_table(self):
        """Create orders table if not exists"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS orders (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        order_id TEXT UNIQUE NOT NULL,
                        supplier TEXT NOT NULL,
                        order_date TEXT NOT NULL,
                        expected_delivery TEXT,
                        total_amount REAL NOT NULL,
                        status TEXT DEFAULT 'pending',
                        items TEXT,  -- JSON string
                        invoice_ids TEXT,  -- JSON string of linked invoice IDs
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                conn.commit()
                logger.info("✅ Orders table created/verified")
                
        except Exception as e:
            logger.error(f"❌ Error creating orders table: {e}")
    
    def sequential_invoice_order_matching(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Use MCP Sequential Thinking to match invoice with existing orders
        
        Args:
            invoice_data: Invoice data from processing pipeline
            
        Returns:
            Matching results with sequential thinking analysis
        """
        try:
            logger.info(f"🧠 Sequential order matching for: {invoice_data.get('kontrahent', 'Unknown')}")
            
            # Get potential order matches
            potential_orders = self._get_potential_order_matches(invoice_data)
            
            if not potential_orders:
                return {
                    "order_match_found": False,
                    "reason": "No potential orders found for this supplier",
                    "recommendation": "Create new order or process as standalone invoice"
                }
            
            # Use Sequential Thinking for intelligent matching
            matching_context = {
                "invoice_data": invoice_data,
                "potential_orders": potential_orders,
                "matching_goal": "Find best order match for this invoice"
            }
            
            # Step 1: Supplier validation
            step1 = self._sequential_step(
                thought="Validating supplier match between invoice and potential orders",
                step_number=1,
                total_steps=5,
                context=matching_context
            )
            
            # Step 2: Amount comparison
            step2 = self._sequential_step(
                thought="Comparing invoice amounts with order totals and remaining balances",
                step_number=2, 
                total_steps=5,
                context=matching_context
            )
            
            # Step 3: Date range validation
            step3 = self._sequential_step(
                thought="Validating invoice date against order date and expected delivery window",
                step_number=3,
                total_steps=5,
                context=matching_context
            )
            
            # Step 4: Item/description analysis
            step4 = self._sequential_step(
                thought="Analyzing invoice items/description for match with order specifications",
                step_number=4,
                total_steps=5,
                context=matching_context
            )
            
            # Step 5: Final matching decision
            step5 = self._sequential_step(
                thought="Making final order-invoice matching decision with confidence scoring",
                step_number=5,
                total_steps=5,
                context=matching_context
            )
            
            # Analyze matches and make recommendation
            best_match = self._analyze_order_matches(invoice_data, potential_orders)
            
            return {
                "order_match_found": bool(best_match),
                "matched_order": best_match,
                "sequential_analysis": [step1, step2, step3, step4, step5],
                "confidence_score": best_match.get('confidence', 0.0) if best_match else 0.0,
                "recommendation": self._get_matching_recommendation(best_match),
                "all_potential_matches": potential_orders
            }
            
        except Exception as e:
            logger.error(f"❌ Error in sequential order matching: {e}")
            return {"order_match_found": False, "error": str(e)}
    
    def create_order(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create new order with sequential validation
        
        Args:
            order_data: Order information
            
        Returns:
            Creation result
        """
        try:
            logger.info(f"📋 Creating order for supplier: {order_data.get('supplier')}")
            
            # Sequential validation of order data
            validation_result = self._sequential_order_validation(order_data)
            
            if not validation_result.get('valid', False):
                return {
                    "success": False,
                    "error": validation_result.get('error', 'Validation failed'),
                    "validation_details": validation_result
                }
            
            # Create order in database
            order_id = order_data.get('order_id', f"ORD_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO orders (order_id, supplier, order_date, expected_delivery, 
                                      total_amount, status, items)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    order_id,
                    order_data['supplier'],
                    order_data['order_date'],
                    order_data.get('expected_delivery'),
                    order_data['total_amount'],
                    order_data.get('status', 'pending'),
                    json.dumps(order_data.get('items', []))
                ))
                conn.commit()
                
            logger.info(f"✅ Order {order_id} created successfully")
            return {
                "success": True,
                "order_id": order_id,
                "validation_result": validation_result
            }
            
        except Exception as e:
            logger.error(f"❌ Error creating order: {e}")
            return {"success": False, "error": str(e)}
    
    def link_invoice_to_order(self, invoice_id: str, order_id: str) -> Dict[str, Any]:
        """
        Link invoice to existing order with sequential validation
        
        Args:
            invoice_id: ID of invoice to link
            order_id: ID of order to link to
            
        Returns:
            Linking result
        """
        try:
            logger.info(f"🔗 Linking invoice {invoice_id} to order {order_id}")
            
            # Get order details
            order = self.get_order(order_id)
            if not order:
                return {"success": False, "error": "Order not found"}
            
            # Update order with invoice link
            current_invoice_ids = json.loads(order.get('invoice_ids', '[]'))
            if invoice_id not in current_invoice_ids:
                current_invoice_ids.append(invoice_id)
                
                # Update order status based on sequential analysis
                new_status = self._determine_order_status(order, current_invoice_ids)
                
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        UPDATE orders 
                        SET invoice_ids = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE order_id = ?
                    """, (json.dumps(current_invoice_ids), new_status, order_id))
                    conn.commit()
                    
                logger.info(f"✅ Invoice {invoice_id} linked to order {order_id}, status: {new_status}")
                return {
                    "success": True,
                    "new_status": new_status,
                    "linked_invoices": current_invoice_ids
                }
            else:
                return {"success": False, "error": "Invoice already linked to this order"}
                
        except Exception as e:
            logger.error(f"❌ Error linking invoice to order: {e}")
            return {"success": False, "error": str(e)}
    
    def get_order_status_dashboard(self) -> Dict[str, Any]:
        """Get comprehensive order status dashboard"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                # Get order statistics
                cursor.execute("""
                    SELECT 
                        status,
                        COUNT(*) as count,
                        SUM(total_amount) as total_value
                    FROM orders
                    GROUP BY status
                """)
                
                status_stats = {}
                for row in cursor.fetchall():
                    status_stats[row['status']] = {
                        'count': row['count'],
                        'total_value': row['total_value']
                    }
                
                # Get recent orders
                cursor.execute("""
                    SELECT * FROM orders
                    ORDER BY created_at DESC
                    LIMIT 10
                """)
                
                recent_orders = []
                for row in cursor.fetchall():
                    recent_orders.append(dict(row))
                    
                return {
                    "status_statistics": status_stats,
                    "recent_orders": recent_orders,
                    "total_orders": sum(stat['count'] for stat in status_stats.values()),
                    "total_value": sum(stat['total_value'] for stat in status_stats.values())
                }
                
        except Exception as e:
            logger.error(f"❌ Error getting order dashboard: {e}")
            return {"error": str(e)}
    
    def get_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        """Get specific order by ID"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,))
                
                row = cursor.fetchone()
                return dict(row) if row else None
                
        except Exception as e:
            logger.error(f"❌ Error getting order {order_id}: {e}")
            return None
    
    def _get_potential_order_matches(self, invoice_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find potential order matches for invoice"""
        try:
            supplier = invoice_data.get('kontrahent', '').lower().strip()
            invoice_amount = float(invoice_data.get('kwota_brutto', 0))
            
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                # Find orders from same supplier that are not completed
                cursor.execute("""
                    SELECT * FROM orders 
                    WHERE LOWER(supplier) LIKE ? 
                    AND status IN ('pending', 'delivered', 'partially_invoiced')
                    AND ABS(total_amount - ?) < (total_amount * 0.2)  -- Within 20% of amount
                    ORDER BY order_date DESC
                """, (f"%{supplier}%", invoice_amount))
                
                matches = []
                for row in cursor.fetchall():
                    order_dict = dict(row)
                    # Calculate confidence score based on supplier match and amount similarity
                    confidence = self._calculate_order_match_confidence(invoice_data, order_dict)
                    order_dict['confidence'] = confidence
                    matches.append(order_dict)
                    
                return matches
                
        except Exception as e:
            logger.error(f"❌ Error finding potential order matches: {e}")
            return []
    
    def _calculate_order_match_confidence(self, invoice_data: Dict[str, Any], 
                                        order_data: Dict[str, Any]) -> float:
        """Calculate confidence score for order-invoice match"""
        confidence = 0.0
        
        # Supplier name similarity (40% weight)
        invoice_supplier = invoice_data.get('kontrahent', '').lower()
        order_supplier = order_data.get('supplier', '').lower()
        
        if invoice_supplier in order_supplier or order_supplier in invoice_supplier:
            confidence += 0.4
        elif any(word in order_supplier for word in invoice_supplier.split() if len(word) > 3):
            confidence += 0.2
            
        # Amount similarity (30% weight)
        invoice_amount = float(invoice_data.get('kwota_brutto', 0))
        order_amount = float(order_data.get('total_amount', 0))
        
        if invoice_amount > 0 and order_amount > 0:
            amount_diff = abs(invoice_amount - order_amount) / max(invoice_amount, order_amount)
            if amount_diff < 0.05:  # Within 5%
                confidence += 0.3
            elif amount_diff < 0.15:  # Within 15%
                confidence += 0.2
            elif amount_diff < 0.25:  # Within 25%
                confidence += 0.1
                
        # Date proximity (20% weight)
        try:
            invoice_date = datetime.fromisoformat(invoice_data.get('data_wystawienia', ''))
            order_date = datetime.fromisoformat(order_data.get('order_date', ''))
            expected_delivery = order_data.get('expected_delivery')
            
            if expected_delivery:
                delivery_date = datetime.fromisoformat(expected_delivery)
                if order_date <= invoice_date <= delivery_date + timedelta(days=30):
                    confidence += 0.2
            else:
                # If no expected delivery, check if invoice is after order
                if invoice_date >= order_date:
                    days_diff = (invoice_date - order_date).days
                    if days_diff <= 30:
                        confidence += 0.2
                    elif days_diff <= 90:
                        confidence += 0.1
        except:
            pass  # Skip date validation if dates are invalid
            
        # Order status (10% weight)
        order_status = order_data.get('status', '')
        if order_status in ['delivered', 'pending']:
            confidence += 0.1
            
        return min(confidence, 1.0)
    
    def _sequential_step(self, thought: str, step_number: int, total_steps: int, 
                        context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute sequential thinking step for order management"""
        return self.mcp_service._think_step(thought, step_number, total_steps, context)
    
    def _sequential_order_validation(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sequential validation of order data"""
        errors = []
        
        # Required fields validation
        required_fields = ['supplier', 'order_date', 'total_amount']
        for field in required_fields:
            if not order_data.get(field):
                errors.append(f"Missing required field: {field}")
                
        # Amount validation
        try:
            amount = float(order_data.get('total_amount', 0))
            if amount <= 0:
                errors.append("Total amount must be greater than 0")
        except ValueError:
            errors.append("Invalid total amount format")
            
        # Date validation
        try:
            datetime.fromisoformat(order_data.get('order_date', ''))
        except ValueError:
            errors.append("Invalid order date format (use YYYY-MM-DD)")
            
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "validated_fields": list(order_data.keys())
        }
    
    def _analyze_order_matches(self, invoice_data: Dict[str, Any], 
                             potential_orders: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Analyze order matches and return best match"""
        if not potential_orders:
            return None
            
        # Sort by confidence and return best match if confidence > 0.7
        potential_orders.sort(key=lambda x: x.get('confidence', 0), reverse=True)
        best_match = potential_orders[0]
        
        if best_match.get('confidence', 0) >= 0.7:
            return best_match
            
        return None
    
    def _get_matching_recommendation(self, best_match: Optional[Dict[str, Any]]) -> str:
        """Get recommendation based on matching result"""
        if not best_match:
            return "No confident order match found. Process as standalone invoice or create new order."
            
        confidence = best_match.get('confidence', 0)
        if confidence >= 0.9:
            return "High confidence match found. Recommend automatic linking."
        elif confidence >= 0.7:
            return "Good match found. Recommend linking with user confirmation."
        else:
            return "Low confidence match. Manual review recommended."
    
    def _determine_order_status(self, order: Dict[str, Any], invoice_ids: List[str]) -> str:
        """Determine order status based on linked invoices"""
        if not invoice_ids:
            return 'pending'
        elif len(invoice_ids) == 1:
            return 'invoiced'
        else:
            return 'partially_invoiced'  # Multiple invoices for one order


# Singleton instance
_order_management_service = None

def get_order_management_service() -> OrderManagementService:
    """Get singleton Order Management Service instance"""
    global _order_management_service
    if _order_management_service is None:
        _order_management_service = OrderManagementService()
    return _order_management_service
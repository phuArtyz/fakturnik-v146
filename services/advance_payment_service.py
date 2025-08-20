#!/usr/bin/env python3
"""
Advance Payment Service - Sequential Thinking Enhanced
Comprehensive system for managing advance payments (zaliczki) with AI intelligence
"""

import logging
import json
import sqlite3
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

from services.mcp_sequential_service import get_mcp_sequential_service

logger = logging.getLogger(__name__)


class PaymentStatus(Enum):
    PENDING = "pending"
    PAID = "paid" 
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    OVERDUE = "overdue"


class PaymentType(Enum):
    PERCENTAGE = "percentage"
    FIXED_AMOUNT = "fixed_amount"
    MILESTONE = "milestone"


@dataclass
class AdvancePayment:
    """Advance Payment data model"""
    id: Optional[int] = None
    invoice_id: Optional[int] = None
    contractor: str = ""
    advance_amount: Decimal = Decimal('0.00')
    remaining_amount: Decimal = Decimal('0.00')
    total_amount: Decimal = Decimal('0.00')
    payment_date: Optional[str] = None
    due_date: Optional[str] = None
    status: PaymentStatus = PaymentStatus.PENDING
    payment_type: PaymentType = PaymentType.PERCENTAGE
    percentage: Optional[Decimal] = None
    description: str = ""
    sequential_analysis: Dict[str, Any] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        result = asdict(self)
        # Convert Decimal to float for JSON
        result['advance_amount'] = float(self.advance_amount)
        result['remaining_amount'] = float(self.remaining_amount)
        result['total_amount'] = float(self.total_amount)
        if self.percentage:
            result['percentage'] = float(self.percentage)
        result['status'] = self.status.value
        result['payment_type'] = self.payment_type.value
        return result


@dataclass 
class PaymentMilestone:
    """Payment milestone for complex advance payments"""
    id: Optional[int] = None
    advance_payment_id: int = 0
    milestone_name: str = ""
    amount: Decimal = Decimal('0.00')
    due_date: Optional[str] = None
    status: PaymentStatus = PaymentStatus.PENDING
    completion_date: Optional[str] = None
    created_at: Optional[str] = None


class AdvancePaymentService:
    """
    Advanced Payment Service with Sequential Thinking Intelligence
    
    Provides comprehensive advance payment management with:
    - Sequential document analysis
    - Intelligent payment detection
    - Automated workflow management
    - Risk assessment and monitoring
    """
    
    def __init__(self, db_path: str = "data/fakturnik.db"):
        """Initialize advance payment service"""
        self.db_path = db_path
        self.mcp_service = get_mcp_sequential_service()
        self._initialize_database()
        logger.info("💰 AdvancePaymentService initialized")
        
    def _initialize_database(self):
        """Create database tables if they don't exist"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS advance_payments (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        invoice_id INTEGER,
                        contractor TEXT NOT NULL,
                        advance_amount DECIMAL(10,2) NOT NULL,
                        remaining_amount DECIMAL(10,2) NOT NULL,
                        total_amount DECIMAL(10,2) NOT NULL,
                        payment_date DATE,
                        due_date DATE,
                        status TEXT CHECK(status IN ('pending', 'paid', 'completed', 'cancelled', 'overdue')) DEFAULT 'pending',
                        payment_type TEXT CHECK(payment_type IN ('percentage', 'fixed_amount', 'milestone')) DEFAULT 'percentage',
                        percentage DECIMAL(5,2),
                        description TEXT,
                        sequential_analysis TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (invoice_id) REFERENCES faktury(id)
                    )
                """)
                
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS payment_milestones (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        advance_payment_id INTEGER NOT NULL,
                        milestone_name TEXT NOT NULL,
                        amount DECIMAL(10,2) NOT NULL,
                        due_date DATE,
                        status TEXT CHECK(status IN ('pending', 'completed', 'overdue')) DEFAULT 'pending',
                        completion_date DATE,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (advance_payment_id) REFERENCES advance_payments(id)
                    )
                """)
                
                conn.commit()
                logger.info("✅ Advance payment database tables initialized")
                
        except Exception as e:
            logger.error(f"❌ Database initialization error: {e}")
            raise
    
    def sequential_detect_advance_payment(self, document_text: str, extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Use Sequential Thinking to detect if document contains advance payment
        
        Args:
            document_text: Raw text from document
            extracted_data: Already extracted invoice data
            
        Returns:
            Detection result with confidence and payment details
        """
        try:
            logger.info("🧠 Starting Sequential Thinking advance payment detection...")
            
            # Use MCP Sequential Service for structured analysis
            sequential_result = self.mcp_service.sequential_analyze_invoice(
                document_text, extracted_data
            )
            
            # Analyze for advance payment indicators
            advance_indicators = self._analyze_advance_payment_indicators(
                document_text, extracted_data
            )
            
            # Sequential thinking process for advance payment detection
            detection_analysis = {
                "is_advance_payment": False,
                "confidence": 0.0,
                "payment_type": None,
                "extracted_terms": {},
                "sequential_insights": sequential_result,
                "indicators": advance_indicators,
                "reasoning": ""
            }
            
            # Check for advance payment keywords and patterns
            advance_keywords = ['zaliczka', 'advance', 'down payment', 'częściowa płatność']  # USUNIĘTO 'przedpłata' - to sposób zapłaty, nie typ dokumentu
            text_lower = document_text.lower()
            
            keyword_matches = [kw for kw in advance_keywords if kw in text_lower]
            
            if keyword_matches:
                detection_analysis["is_advance_payment"] = True
                detection_analysis["confidence"] = min(0.9, len(keyword_matches) * 0.3 + 0.3)
                detection_analysis["reasoning"] = f"Found advance payment keywords: {keyword_matches}"
                
                # Extract payment terms using sequential thinking
                payment_terms = self._extract_payment_terms_sequential(document_text, extracted_data)
                detection_analysis["extracted_terms"] = payment_terms
                
                # Determine payment type
                if payment_terms.get("percentage"):
                    detection_analysis["payment_type"] = "percentage"
                elif payment_terms.get("milestones"):
                    detection_analysis["payment_type"] = "milestone"  
                else:
                    detection_analysis["payment_type"] = "fixed_amount"
            
            logger.info(f"✅ Sequential advance payment detection completed: {detection_analysis['is_advance_payment']}")
            return detection_analysis
            
        except Exception as e:
            logger.error(f"❌ Error in sequential advance payment detection: {e}")
            return {
                "is_advance_payment": False,
                "confidence": 0.0,
                "error": str(e)
            }
    
    def _analyze_advance_payment_indicators(self, text: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze document for advance payment indicators"""
        indicators = {
            "keyword_matches": [],
            "percentage_patterns": [],
            "payment_schedule": False,
            "partial_amount": False,
            "due_date_future": False
        }
        
        text_lower = text.lower()
        
        # Keyword analysis
        keywords = ['zaliczka', 'advance', 'down payment', 'częściowa', 'partial']  # USUNIĘTO 'przedpłata' - to sposób zapłaty, nie typ dokumentu
        indicators["keyword_matches"] = [kw for kw in keywords if kw in text_lower]
        
        # Percentage pattern detection
        import re
        percentage_patterns = re.findall(r'(\d+)%', text)
        indicators["percentage_patterns"] = percentage_patterns
        
        # Amount analysis - check if amount seems partial
        if data.get("kwota_brutto"):
            amount = float(data["kwota_brutto"].replace(",", ".").replace(" ", ""))
            # Heuristic: amounts ending in 0 or 5 might be partial payments
            if amount % 10 == 0 or amount % 5 == 0:
                indicators["partial_amount"] = True
        
        return indicators
    
    def _extract_payment_terms_sequential(self, text: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract payment terms using sequential thinking"""
        terms = {
            "advance_amount": None,
            "percentage": None,
            "due_dates": [],
            "milestones": [],
            "total_amount": None
        }
        
        # Extract percentage if found
        import re
        percentages = re.findall(r'(\d+)%', text)
        if percentages:
            terms["percentage"] = float(percentages[0])
        
        # Extract amount from existing data
        if data.get("kwota_brutto"):
            try:
                amount_str = data["kwota_brutto"].replace(",", ".").replace(" ", "")
                terms["advance_amount"] = float(amount_str)
            except:
                pass
        
        # Look for due dates
        date_patterns = re.findall(r'(\d{1,2}[-./]\d{1,2}[-./]\d{2,4})', text)
        terms["due_dates"] = date_patterns
        
        return terms
    
    def create_advance_payment(self, payment_data: Dict[str, Any]) -> AdvancePayment:
        """
        Create new advance payment with sequential analysis
        
        Args:
            payment_data: Payment information dictionary
            
        Returns:
            Created AdvancePayment object
        """
        try:
            logger.info(f"💰 Creating advance payment for contractor: {payment_data.get('contractor', 'Unknown')}")
            
            # Create AdvancePayment object
            payment = AdvancePayment(
                contractor=payment_data.get('contractor', ''),
                advance_amount=Decimal(str(payment_data.get('advance_amount', 0))),
                remaining_amount=Decimal(str(payment_data.get('remaining_amount', 0))),
                total_amount=Decimal(str(payment_data.get('total_amount', 0))),
                payment_date=payment_data.get('payment_date'),
                due_date=payment_data.get('due_date'),
                status=PaymentStatus(payment_data.get('status', 'pending')),
                payment_type=PaymentType(payment_data.get('payment_type', 'percentage')),
                percentage=Decimal(str(payment_data.get('percentage', 0))) if payment_data.get('percentage') else None,
                description=payment_data.get('description', ''),
                invoice_id=payment_data.get('invoice_id')
            )
            
            # Sequential analysis for the payment
            if payment_data.get('document_text'):
                sequential_analysis = self.sequential_analyze_payment_terms(
                    payment_data['document_text'], payment_data
                )
                payment.sequential_analysis = sequential_analysis
            
            # Save to database
            payment_id = self._save_advance_payment(payment)
            payment.id = payment_id
            
            logger.info(f"✅ Advance payment created with ID: {payment_id}")
            return payment
            
        except Exception as e:
            logger.error(f"❌ Error creating advance payment: {e}")
            raise
    
    def _save_advance_payment(self, payment: AdvancePayment) -> int:
        """Save advance payment to database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO advance_payments (
                        invoice_id, contractor, advance_amount, remaining_amount, total_amount,
                        payment_date, due_date, status, payment_type, percentage, description, sequential_analysis
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    payment.invoice_id,
                    payment.contractor,
                    float(payment.advance_amount),
                    float(payment.remaining_amount),
                    float(payment.total_amount),
                    payment.payment_date,
                    payment.due_date,
                    payment.status.value,
                    payment.payment_type.value,
                    float(payment.percentage) if payment.percentage else None,
                    payment.description,
                    json.dumps(payment.sequential_analysis) if payment.sequential_analysis else None
                ))
                
                payment_id = cursor.lastrowid
                conn.commit()
                return payment_id
                
        except Exception as e:
            logger.error(f"❌ Error saving advance payment: {e}")
            raise
    
    def sequential_analyze_payment_terms(self, document_text: str, payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform sequential analysis of payment terms and conditions
        
        Args:
            document_text: Original document text
            payment_data: Extracted payment data
            
        Returns:
            Sequential analysis results
        """
        try:
            logger.info("🧠 Sequential analysis of payment terms...")
            
            # Use MCP Sequential Service for payment analysis
            analysis = self.mcp_service.sequential_category_suggestion(
                payment_data.get('contractor', ''),
                f"Advance payment: {payment_data.get('description', '')}",
                float(payment_data.get('advance_amount', 0))
            )
            
            # Add payment-specific insights
            payment_insights = {
                "payment_risk_assessment": self._assess_payment_risk(payment_data),
                "cash_flow_impact": self._calculate_cash_flow_impact(payment_data),
                "recommended_tracking": self._recommend_tracking_approach(payment_data),
                "next_actions": self._suggest_next_actions(payment_data)
            }
            
            # Combine analyses
            analysis["payment_insights"] = payment_insights
            analysis["analysis_timestamp"] = datetime.now().isoformat()
            
            return analysis
            
        except Exception as e:
            logger.error(f"❌ Error in sequential payment analysis: {e}")
            return {"error": str(e)}
    
    def _assess_payment_risk(self, payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Assess risk factors for the advance payment"""
        risk_factors = {
            "risk_level": "low",
            "factors": [],
            "score": 0.0
        }
        
        # Amount-based risk
        amount = float(payment_data.get('advance_amount', 0))
        if amount > 10000:
            risk_factors["factors"].append("High amount (>10k PLN)")
            risk_factors["score"] += 0.3
        
        # Payment type risk
        if payment_data.get('payment_type') == 'milestone':
            risk_factors["factors"].append("Complex milestone payment")
            risk_factors["score"] += 0.2
        
        # Due date risk
        if payment_data.get('due_date'):
            try:
                due_date = datetime.strptime(payment_data['due_date'], '%Y-%m-%d')
                days_to_due = (due_date - datetime.now()).days
                if days_to_due < 7:
                    risk_factors["factors"].append("Short payment window (<7 days)")
                    risk_factors["score"] += 0.4
            except:
                pass
        
        # Determine risk level
        if risk_factors["score"] > 0.7:
            risk_factors["risk_level"] = "high"
        elif risk_factors["score"] > 0.4:
            risk_factors["risk_level"] = "medium"
        
        return risk_factors
    
    def _calculate_cash_flow_impact(self, payment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate cash flow impact of advance payment"""
        impact = {
            "immediate_cash_flow": float(payment_data.get('advance_amount', 0)),
            "future_cash_flow": float(payment_data.get('remaining_amount', 0)),
            "cash_flow_timing": "positive_immediate"
        }
        
        if payment_data.get('due_date'):
            try:
                due_date = datetime.strptime(payment_data['due_date'], '%Y-%m-%d')
                days_to_due = (due_date - datetime.now()).days
                impact["days_to_completion"] = days_to_due
                
                if days_to_due > 30:
                    impact["cash_flow_timing"] = "positive_long_term"
                elif days_to_due > 7:
                    impact["cash_flow_timing"] = "positive_medium_term"
            except:
                pass
        
        return impact
    
    def _recommend_tracking_approach(self, payment_data: Dict[str, Any]) -> List[str]:
        """Recommend tracking approach based on payment characteristics"""
        recommendations = []
        
        amount = float(payment_data.get('advance_amount', 0))
        payment_type = payment_data.get('payment_type', 'percentage')
        
        if amount > 5000:
            recommendations.append("Enable automated reminder notifications")
            recommendations.append("Schedule weekly status check")
        
        if payment_type == 'milestone':
            recommendations.append("Create detailed milestone tracking")
            recommendations.append("Set up completion verification process")
        
        if payment_data.get('due_date'):
            recommendations.append("Set calendar reminder 3 days before due date")
        
        recommendations.append("Monitor contractor communication")
        
        return recommendations
    
    def _suggest_next_actions(self, payment_data: Dict[str, Any]) -> List[str]:
        """Suggest immediate next actions for payment management"""
        actions = []
        
        status = payment_data.get('status', 'pending')
        
        if status == 'pending':
            actions.append("Send payment confirmation to contractor")
            actions.append("Add to payment tracking system")
            
        if payment_data.get('due_date'):
            actions.append("Schedule payment reminder")
            
        if float(payment_data.get('advance_amount', 0)) > 10000:
            actions.append("Request payment confirmation document")
            actions.append("Update cash flow forecast")
        
        actions.append("Sync with accounting system")
        
        return actions
    
    def get_all_advance_payments(self, status_filter: Optional[str] = None) -> List[AdvancePayment]:
        """Get all advance payments with optional status filter"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                query = "SELECT * FROM advance_payments"
                params = []
                
                if status_filter:
                    query += " WHERE status = ?"
                    params.append(status_filter)
                
                query += " ORDER BY created_at DESC"
                
                cursor = conn.cursor()
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                # Convert to AdvancePayment objects
                payments = []
                for row in rows:
                    payment = self._row_to_advance_payment(row)
                    payments.append(payment)
                
                logger.info(f"📊 Retrieved {len(payments)} advance payments")
                return payments
                
        except Exception as e:
            logger.error(f"❌ Error retrieving advance payments: {e}")
            return []
    
    def _row_to_advance_payment(self, row: tuple) -> AdvancePayment:
        """Convert database row to AdvancePayment object"""
        return AdvancePayment(
            id=row[0],
            invoice_id=row[1],
            contractor=row[2],
            advance_amount=Decimal(str(row[3])),
            remaining_amount=Decimal(str(row[4])),
            total_amount=Decimal(str(row[5])),
            payment_date=row[6],
            due_date=row[7],
            status=PaymentStatus(row[8]),
            payment_type=PaymentType(row[9]),
            percentage=Decimal(str(row[10])) if row[10] else None,
            description=row[11],
            sequential_analysis=json.loads(row[12]) if row[12] else None,
            created_at=row[13],
            updated_at=row[14]
        )
    
    def update_payment_status(self, payment_id: int, new_status: str) -> bool:
        """Update payment status with automatic calculations"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE advance_payments 
                    SET status = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (new_status, payment_id))
                
                if cursor.rowcount > 0:
                    conn.commit()
                    logger.info(f"✅ Payment {payment_id} status updated to {new_status}")
                    return True
                else:
                    logger.warning(f"⚠️ Payment {payment_id} not found for status update")
                    return False
                    
        except Exception as e:
            logger.error(f"❌ Error updating payment status: {e}")
            return False
    
    def get_payment_statistics(self) -> Dict[str, Any]:
        """Get comprehensive payment statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Basic counts
                cursor.execute("SELECT COUNT(*) FROM advance_payments")
                total_payments = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM advance_payments WHERE status = 'pending'")
                pending_payments = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM advance_payments WHERE status = 'completed'")
                completed_payments = cursor.fetchone()[0]
                
                # Amount statistics
                cursor.execute("SELECT SUM(advance_amount) FROM advance_payments WHERE status != 'cancelled'")
                total_advance_amount = cursor.fetchone()[0] or 0
                
                cursor.execute("SELECT SUM(remaining_amount) FROM advance_payments WHERE status IN ('pending', 'paid')")
                total_remaining_amount = cursor.fetchone()[0] or 0
                
                statistics = {
                    "total_payments": total_payments,
                    "pending_payments": pending_payments,
                    "completed_payments": completed_payments,
                    "completion_rate": (completed_payments / total_payments * 100) if total_payments > 0 else 0,
                    "total_advance_amount": float(total_advance_amount),
                    "total_remaining_amount": float(total_remaining_amount),
                    "generated_at": datetime.now().isoformat()
                }
                
                logger.info("📊 Payment statistics generated")
                return statistics
                
        except Exception as e:
            logger.error(f"❌ Error generating payment statistics: {e}")
            return {}


# Singleton instance
_advance_payment_service = None

def get_advance_payment_service() -> AdvancePaymentService:
    """Get singleton AdvancePaymentService instance"""
    global _advance_payment_service
    if _advance_payment_service is None:
        _advance_payment_service = AdvancePaymentService()
    return _advance_payment_service
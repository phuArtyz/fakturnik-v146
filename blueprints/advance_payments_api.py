#!/usr/bin/env python3
"""
Advance Payments API - REST endpoints for advance payment management
Sequential Thinking enhanced advance payment system integration
"""

import logging
import json
from datetime import datetime
from flask import Blueprint, request, jsonify, render_template
from functools import wraps

from services.advance_payment_service import get_advance_payment_service, PaymentStatus, PaymentType
from services.advance_payment_classifier import get_advance_payment_classifier
from auth.auth_manager import AuthManager

logger = logging.getLogger(__name__)

# Create blueprint
advance_payments_bp = Blueprint('advance_payments', __name__)


def handle_api_errors(f):
    """Decorator for consistent API error handling"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except Exception as e:
            logger.error(f"❌ API Error in {f.__name__}: {e}")
            return jsonify({
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }), 500
    return decorated_function


def require_auth(f):
    """Simple auth wrapper using Flask's g object"""
    @wraps(f)
    def decorated(*args, **kwargs):
        from flask import g
        if not hasattr(g, 'user') or not g.user:
            return jsonify({"error": "Authentication required"}), 401
        return f(*args, **kwargs)
    return decorated

@advance_payments_bp.route('/zaliczki')
@require_auth
def advance_payments_page():
    """Render advance payments management page"""
    try:
        logger.info("📋 Loading advance payments management page")
        return render_template('advance_payments.html')
    except Exception as e:
        logger.error(f"❌ Error loading advance payments page: {e}")
        return f"Error loading advance payments: {e}", 500


@advance_payments_bp.route('/api/advance-payments')
@require_auth
@handle_api_errors
def get_advance_payments():
    """Get all advance payments with optional filtering"""
    status_filter = request.args.get('status')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    
    logger.info(f"📊 API: Getting advance payments (status: {status_filter}, page: {page})")
    
    service = get_advance_payment_service()
    payments = service.get_all_advance_payments(status_filter)
    
    # Pagination
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_payments = payments[start_idx:end_idx]
    
    # Convert to dict format
    payments_data = [payment.to_dict() for payment in paginated_payments]
    
    response = {
        "success": True,
        "data": payments_data,
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": len(payments),
            "pages": (len(payments) + per_page - 1) // per_page
        },
        "timestamp": datetime.now().isoformat()
    }
    
    logger.info(f"✅ Returned {len(payments_data)} advance payments")
    return jsonify(response)


@advance_payments_bp.route('/api/advance-payments', methods=['POST'])
@require_auth
@handle_api_errors
def create_advance_payment():
    """Create new advance payment"""
    data = request.get_json()
    
    if not data:
        return jsonify({"success": False, "error": "No data provided"}), 400
    
    logger.info(f"💰 API: Creating advance payment for {data.get('contractor', 'Unknown')}")
    
    # Validate required fields
    required_fields = ['contractor', 'advance_amount', 'total_amount']
    missing_fields = [field for field in required_fields if not data.get(field)]
    
    if missing_fields:
        return jsonify({
            "success": False,
            "error": f"Missing required fields: {', '.join(missing_fields)}"
        }), 400
    
    # Calculate remaining amount if not provided
    if not data.get('remaining_amount'):
        advance_amount = float(data['advance_amount'])
        total_amount = float(data['total_amount'])
        data['remaining_amount'] = total_amount - advance_amount
    
    # Set default values
    data.setdefault('status', 'pending')
    data.setdefault('payment_type', 'percentage')
    data.setdefault('description', f"Advance payment for {data['contractor']}")
    
    # Create payment
    service = get_advance_payment_service()
    payment = service.create_advance_payment(data)
    
    response = {
        "success": True,
        "data": payment.to_dict(),
        "message": f"Advance payment created with ID {payment.id}",
        "timestamp": datetime.now().isoformat()
    }
    
    logger.info(f"✅ Advance payment created: ID {payment.id}")
    return jsonify(response), 201


@advance_payments_bp.route('/api/advance-payments/<int:payment_id>')
@require_auth
@handle_api_errors
def get_advance_payment(payment_id):
    """Get specific advance payment by ID"""
    logger.info(f"📋 API: Getting advance payment {payment_id}")
    
    service = get_advance_payment_service()
    payments = service.get_all_advance_payments()
    
    payment = next((p for p in payments if p.id == payment_id), None)
    
    if not payment:
        return jsonify({
            "success": False,
            "error": f"Advance payment {payment_id} not found"
        }), 404
    
    response = {
        "success": True,
        "data": payment.to_dict(),
        "timestamp": datetime.now().isoformat()
    }
    
    return jsonify(response)


@advance_payments_bp.route('/api/advance-payments/<int:payment_id>', methods=['PUT'])
@require_auth
@handle_api_errors
def update_advance_payment(payment_id):
    """Update advance payment"""
    data = request.get_json()
    
    if not data:
        return jsonify({"success": False, "error": "No data provided"}), 400
    
    logger.info(f"📝 API: Updating advance payment {payment_id}")
    
    service = get_advance_payment_service()
    
    # Update status if provided
    if 'status' in data:
        success = service.update_payment_status(payment_id, data['status'])
        if not success:
            return jsonify({
                "success": False,
                "error": f"Failed to update payment {payment_id} status"
            }), 400
    
    # Get updated payment
    payments = service.get_all_advance_payments()
    payment = next((p for p in payments if p.id == payment_id), None)
    
    if not payment:
        return jsonify({
            "success": False,
            "error": f"Advance payment {payment_id} not found"
        }), 404
    
    response = {
        "success": True,
        "data": payment.to_dict(),
        "message": f"Advance payment {payment_id} updated",
        "timestamp": datetime.now().isoformat()
    }
    
    logger.info(f"✅ Advance payment {payment_id} updated")
    return jsonify(response)


@advance_payments_bp.route('/api/advance-payments/<int:payment_id>', methods=['DELETE'])
@require_auth
@handle_api_errors
def delete_advance_payment(payment_id):
    """Cancel advance payment (soft delete)"""
    logger.info(f"🗑️ API: Cancelling advance payment {payment_id}")
    
    service = get_advance_payment_service()
    success = service.update_payment_status(payment_id, 'cancelled')
    
    if not success:
        return jsonify({
            "success": False,
            "error": f"Failed to cancel payment {payment_id}"
        }), 400
    
    response = {
        "success": True,
        "message": f"Advance payment {payment_id} cancelled",
        "timestamp": datetime.now().isoformat()
    }
    
    logger.info(f"✅ Advance payment {payment_id} cancelled")
    return jsonify(response)


@advance_payments_bp.route('/api/advance-payments/statistics')
@require_auth
@handle_api_errors
def get_payment_statistics():
    """Get advance payment statistics"""
    logger.info("📊 API: Getting advance payment statistics")
    
    service = get_advance_payment_service()
    stats = service.get_payment_statistics()
    
    response = {
        "success": True,
        "data": stats,
        "timestamp": datetime.now().isoformat()
    }
    
    logger.info("✅ Payment statistics retrieved")
    return jsonify(response)


@advance_payments_bp.route('/api/advance-payments/classify-document', methods=['POST'])
@require_auth
@handle_api_errors
def classify_document():
    """Classify document for advance payment using Sequential Thinking"""
    data = request.get_json()
    
    if not data or not data.get('document_text'):
        return jsonify({
            "success": False,
            "error": "Document text is required"
        }), 400
    
    logger.info("🧠 API: Classifying document for advance payment")
    
    classifier = get_advance_payment_classifier()
    
    # Perform sequential classification
    classification = classifier.sequential_classify_document(
        document_text=data['document_text'],
        ocr_data=data.get('ocr_data', {}),
        extracted_data=data.get('extracted_data', {})
    )
    
    # Convert to JSON-serializable format
    result = {
        "is_advance_payment": classification.is_advance_payment,
        "confidence": classification.confidence,
        "payment_type": classification.payment_type,
        "extracted_terms": classification.extracted_terms,
        "indicators": classification.indicators,
        "reasoning": classification.reasoning,
        "risk_assessment": classification.risk_assessment,
        "sequential_analysis": classification.sequential_analysis
    }
    
    response = {
        "success": True,
        "data": result,
        "timestamp": datetime.now().isoformat()
    }
    
    logger.info(f"✅ Document classified: {classification.is_advance_payment} (confidence: {classification.confidence:.2f})")
    return jsonify(response)


@advance_payments_bp.route('/api/advance-payments/auto-detect', methods=['POST'])
@require_auth
@handle_api_errors
def auto_detect_and_create():
    """Auto-detect advance payment from document and create if found"""
    data = request.get_json()
    
    if not data or not data.get('document_text'):
        return jsonify({
            "success": False,
            "error": "Document text is required"
        }), 400
    
    logger.info("🤖 API: Auto-detecting and creating advance payment from document")
    
    # Step 1: Classify document
    classifier = get_advance_payment_classifier()
    classification = classifier.sequential_classify_document(
        document_text=data['document_text'],
        ocr_data=data.get('ocr_data', {}),
        extracted_data=data.get('extracted_data', {})
    )
    
    response = {
        "success": True,
        "classification": {
            "is_advance_payment": classification.is_advance_payment,
            "confidence": classification.confidence,
            "payment_type": classification.payment_type,
            "reasoning": classification.reasoning
        },
        "timestamp": datetime.now().isoformat()
    }
    
    # Step 2: If advance payment detected with high confidence, create it
    if classification.is_advance_payment and classification.confidence > 0.6:
        try:
            # Prepare payment data from classification
            payment_data = {
                "contractor": data.get('extracted_data', {}).get('kontrahent', 'Unknown'),
                "description": f"Auto-detected advance payment",
                "payment_type": classification.payment_type,
                "document_text": data['document_text'],
                "status": "pending"
            }
            
            # Add extracted terms
            terms = classification.extracted_terms
            if terms.get('advance_amount'):
                payment_data['advance_amount'] = terms['advance_amount']
            if terms.get('advance_percentage'):
                payment_data['percentage'] = terms['advance_percentage']
            
            # Calculate amounts
            if terms.get('advance_amount') and data.get('extracted_data', {}).get('kwota_brutto'):
                try:
                    total_amount = float(data['extracted_data']['kwota_brutto'].replace(',', '.').replace(' ', ''))
                    payment_data['total_amount'] = total_amount
                    payment_data['remaining_amount'] = total_amount - terms['advance_amount']
                except:
                    payment_data['total_amount'] = terms['advance_amount'] * 2  # Fallback estimate
                    payment_data['remaining_amount'] = terms['advance_amount']
            
            # Create payment
            service = get_advance_payment_service()
            payment = service.create_advance_payment(payment_data)
            
            response["auto_created"] = True
            response["payment"] = payment.to_dict()
            response["message"] = f"Advance payment auto-created with ID {payment.id}"
            
            logger.info(f"🤖 Auto-created advance payment: ID {payment.id}")
            
        except Exception as e:
            logger.error(f"❌ Error auto-creating advance payment: {e}")
            response["auto_created"] = False
            response["auto_create_error"] = str(e)
    else:
        response["auto_created"] = False
        response["message"] = "Document not classified as advance payment or confidence too low"
    
    return jsonify(response)


@advance_payments_bp.route('/api/advance-payments/status-options')
@require_auth
@handle_api_errors
def get_status_options():
    """Get available payment status options"""
    statuses = [
        {"value": status.value, "label": status.value.replace('_', ' ').title()}
        for status in PaymentStatus
    ]
    
    payment_types = [
        {"value": ptype.value, "label": ptype.value.replace('_', ' ').title()}
        for ptype in PaymentType
    ]
    
    response = {
        "success": True,
        "data": {
            "statuses": statuses,
            "payment_types": payment_types
        },
        "timestamp": datetime.now().isoformat()
    }
    
    return jsonify(response)


# Register error handlers
@advance_payments_bp.errorhandler(400)
def bad_request(error):
    return jsonify({
        "success": False,
        "error": "Bad request",
        "message": str(error.description),
        "timestamp": datetime.now().isoformat()
    }), 400


@advance_payments_bp.errorhandler(404)
def not_found(error):
    return jsonify({
        "success": False,
        "error": "Not found",
        "message": str(error.description),
        "timestamp": datetime.now().isoformat()
    }), 404


@advance_payments_bp.errorhandler(500)
def internal_error(error):
    logger.error(f"❌ Internal server error: {error}")
    return jsonify({
        "success": False,
        "error": "Internal server error",
        "timestamp": datetime.now().isoformat()
    }), 500


logger.info("💰 Advance Payments API Blueprint initialized")
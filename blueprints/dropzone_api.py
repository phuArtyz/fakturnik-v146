#!/usr/bin/env python3
# 📁 Dropzone API Blueprint - Automated invoice processing from watched folder
# Fakturnik v1.3 - Dropzone workflow for AI-powered invoice review

import os
import json
import time
from datetime import datetime
from flask import Blueprint, request, render_template, jsonify, session, g

# Services
from services.system_memory import get_system_memory
from services.dropzone_manager import DropzoneManager

# Create blueprint
dropzone_bp = Blueprint('dropzone', __name__)

import logging
logger = logging.getLogger(__name__)

# Initialize DropzoneManager
dropzone_manager = None

def get_dropzone_manager():
    """Get or create DropzoneManager instance"""
    global dropzone_manager
    if dropzone_manager is None:
        dropzone_manager = DropzoneManager()
    return dropzone_manager

# Mock dropzone data structure (for demonstration)
# In production, this would be stored in database or file system
MOCK_DROPZONE_QUEUE = [
    {
        'file_id': 'dz_001',
        'file_name': 'faktura_ABC_123.pdf',
        'status': 'processed',
        'needs_review': True,
        'created_at': '2025-08-02T10:30:00Z',
        'result': {
            'success': True,
            'data': {
                'kontrahent': 'ABC Company Sp. z o.o.',
                'numer_faktury': 'ABC/2025/123',
                'nip': '1234567890',
                'kwota_netto': 1000.00,
                'vat': 230.00,
                'kwota_brutto': 1230.00,
                'data_wystawienia': '2025-08-01',
                'status_platnosci': 'Nieopłacona',
                'kategoria': '',
                'lokal': '',
                'temp_file_path': '/tmp/dropzone/abc_123.pdf'
            },
            'confidence': {
                'overall': 0.75,
                'kontrahent': 0.8,
                'amounts': 0.7
            }
        }
    },
    {
        'file_id': 'dz_002', 
        'file_name': 'rachunek_XYZ_456.pdf',
        'status': 'processed',
        'needs_review': True,
        'created_at': '2025-08-02T11:15:00Z',
        'result': {
            'success': True,
            'data': {
                'kontrahent': 'XYZ Services Ltd.',
                'numer_faktury': 'XYZ/456/2025',
                'nip': '9876543210',
                'kwota_netto': 2500.00,
                'vat': 575.00,
                'kwota_brutto': 3075.00,
                'data_wystawienia': '2025-08-02',
                'status_platnosci': 'Nieopłacona',
                'kategoria': '',
                'lokal': '',
                'temp_file_path': '/tmp/dropzone/xyz_456.pdf'
            },
            'confidence': {
                'overall': 0.65,
                'kontrahent': 0.9,
                'amounts': 0.4
            }
        }
    },
    {
        'file_id': 'dz_003',
        'file_name': 'error_document.pdf',
        'status': 'error',
        'needs_review': False,
        'created_at': '2025-08-02T09:45:00Z',
        'result': {
            'success': False,
            'error': 'Unable to extract text from document'
        }
    }
]

# REMOVED: Conflict with main.py /dropzone route
# @dropzone_bp.route('/dropzone', endpoint='dashboard') 
# Use main.py route instead

@dropzone_bp.route('/dropzone-old', endpoint='dashboard_old')
def dropzone_dashboard_old():
    """OLD dropzone dashboard - use /dropzone-old to access"""
    if not g.get('user'):
        from flask import redirect, url_for
        return redirect(url_for('auth.login'))
    
    # Calculate stats
    total = len(MOCK_DROPZONE_QUEUE)
    pending = len([item for item in MOCK_DROPZONE_QUEUE if item['status'] == 'processed' and item['needs_review']])
    errors = len([item for item in MOCK_DROPZONE_QUEUE if item['status'] == 'error'])
    completed = len([item for item in MOCK_DROPZONE_QUEUE if item['status'] == 'completed'])
    
    stats = {
        'total': total,
        'pending': pending,
        'errors': errors,
        'completed': completed
    }
    
    memory = get_system_memory()
    return render_template('dropzone_dashboard.html',
                         stats=stats,
                         kategorie=memory.get_kategorie(),
                         lokale=memory.get_lokale())

@dropzone_bp.route('/api/dropzone/queue', methods=['GET'])
def get_dropzone_queue():
    """API endpoint to get dropzone queue items from Google Drive"""
    try:
        manager = get_dropzone_manager()
        
        # Check for new files and process them
        result = manager.check_and_process_new_files(skip_move=False)
        
        # Get files from processing folder that need review
        processing_files = []
        if 'processing_files' in result:
            processing_files = result['processing_files']
        
        return jsonify({
            'success': True,
            'queue': processing_files,
            'count': len(processing_files),
            'stats': result.get('stats', {}),
            'processed_count': result.get('processed_count', 0)
        })
        
    except Exception as e:
        logger.error(f"❌ Dropzone queue error: {e}")
        # Fallback to empty queue
        return jsonify({
            'success': False,
            'error': str(e),
            'queue': [],
            'count': 0
        }), 500

@dropzone_bp.route('/api/dropzone/edit/<file_id>', methods=['GET'])
def edit_dropzone_item(file_id):
    """Redirect to editor for dropzone item"""
    # Find item in queue
    item = next((item for item in MOCK_DROPZONE_QUEUE if item['file_id'] == file_id), None)
    
    if not item or not item.get('result', {}).get('success'):
        return jsonify({'error': 'Item not found or not processable'}), 404
    
    # Store data in session for editor
    session_id = f"dropzone_{int(time.time())}_{file_id}"
    session[f'dropzone_data_{session_id}'] = item['result']['data']
    
    # Return redirect URL
    return jsonify({
        'success': True,
        'editor_url': f'/editor/dropzone/{session_id}'
    })

@dropzone_bp.route('/api/dropzone/save-from-editor', methods=['POST'])
def save_from_editor():
    """Save edited invoice data from editor"""
    try:
        # Get form data (from editor submission)
        data = request.get_json() if request.is_json else request.form.to_dict()
        
        # Extract dropzone item ID
        dropzone_item_id = data.get('dropzone_item_id')
        if not dropzone_item_id:
            return jsonify({'error': 'Missing dropzone item ID'}), 400
        
        # In real implementation, this would save to database
        # For now, just simulate success
        logger.info(f"💾 Dropzone: Saving edited data for item {dropzone_item_id}")
        logger.info(f"💾 Data: kontrahent={data.get('kontrahent')}, brutto={data.get('kwota_brutto')}")
        
        # Simulate moving item from "needs_review" to "completed"
        for item in MOCK_DROPZONE_QUEUE:
            if item['file_id'] == dropzone_item_id:
                item['status'] = 'completed'
                item['needs_review'] = False
                break
        
        return jsonify({
            'success': True,
            'message': 'Faktura została zapisana pomyślnie',
            'redirect_url': '/dropzone'
        })
        
    except Exception as e:
        logger.error(f"❌ Error saving dropzone item: {e}")
        return jsonify({'error': str(e)}), 500

@dropzone_bp.route('/api/dropzone/reject/<file_id>', methods=['POST'])
def reject_dropzone_item(file_id):
    """Reject/delete a dropzone item"""
    try:
        # Find and remove item
        global MOCK_DROPZONE_QUEUE
        MOCK_DROPZONE_QUEUE = [item for item in MOCK_DROPZONE_QUEUE if item['file_id'] != file_id]
        
        logger.info(f"🗑️ Dropzone: Rejected item {file_id}")
        
        return jsonify({
            'success': True,
            'message': 'Faktura została odrzucona'
        })
        
    except Exception as e:
        logger.error(f"❌ Error rejecting dropzone item: {e}")
        return jsonify({'error': str(e)}), 500

@dropzone_bp.route('/api/dropzone/manual-process', methods=['POST'])
def manual_process():
    """Manually trigger processing of dropzone folder"""
    try:
        # In real implementation, this would scan the dropzone folder
        # and process any new files found
        logger.info("🔄 Dropzone: Manual processing triggered")
        
        # Simulate finding new files
        new_files = []
        
        return jsonify({
            'success': True,
            'message': f'Sprawdzono folder dropzone. Znaleziono {len(new_files)} nowych plików.',
            'new_files': new_files
        })
        
    except Exception as e:
        logger.error(f"❌ Error in manual processing: {e}")
        return jsonify({'error': str(e)}), 500
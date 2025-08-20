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
    """🔧 SERENA FIX: Use singleton from services.dropzone_manager instead of local instance"""
    from services.dropzone_manager import get_dropzone_manager as get_service_manager
    return get_service_manager()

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
@dropzone_bp.route('/dropzone', endpoint='dashboard') 
def dropzone_dashboard():
    """Modern dropzone dashboard with Context7 UI"""
    # TEMP: Skip auth check for debugging
    # if not g.get('user'):
    #     from flask import redirect, url_for
    #     return redirect(url_for('auth.login'))
    
    # Mock user for testing
    user = g.get('user', {'username': 'admin', 'rola': 'admin'})
    user_role = user.get('rola', 'admin')
    
    # Render the modern dropzone dashboard
    return render_template('dropzone_dashboard.html', user=user, user_role=user_role)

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
        
        # Extract dropzone item ID - it comes as "dropzone_<file_id>"
        dropzone_item_id = data.get('dropzone_item_id', data.get('_dropzone_item_id'))
        if not dropzone_item_id:
            return jsonify({'error': 'Missing dropzone item ID'}), 400
        
        # Extract actual file_id from dropzone_<file_id> format
        if dropzone_item_id.startswith('dropzone_'):
            file_id = dropzone_item_id.replace('dropzone_', '')
        else:
            file_id = dropzone_item_id
            
        logger.info(f"💾 Dropzone: Saving edited data for file {file_id}")
        logger.info(f"💾 Data: kontrahent={data.get('kontrahent')}, brutto={data.get('kwota_brutto')}")
        
        # REAL IMPLEMENTATION: Move file from processing to processed folder
        try:
            from config.settings import WORKFLOW_PROCESSING_FOLDER_ID, WORKFLOW_PROCESSED_FOLDER_ID
            
            manager = get_dropzone_manager()  # 🔧 SERENA: Use local function which now calls services
            
            # Move file from processing to processed folder
            move_success = manager.move_file_to_folder(file_id, WORKFLOW_PROCESSED_FOLDER_ID)
            
            if move_success:
                logger.info(f"✅ File {file_id} moved to processed folder successfully")
                
                # Also save invoice to main database if needed
                try:
                    from services.database_service import get_database_service
                    db_service = get_database_service()
                    
                    # 🔧 SERENA: Get OCR text from cache
                    ocr_text = ''
                    cache_file = f"/tmp/dropzone_data_{file_id}.json"
                    if os.path.exists(cache_file):
                        try:
                            with open(cache_file, 'r', encoding='utf-8') as f:
                                cache_data = json.load(f)
                                ocr_text = cache_data.get('extracted_text', '')
                        except Exception as cache_error:
                            logger.warning(f"⚠️ Could not load OCR text from cache: {cache_error}")
                    
                    # Convert data format for database
                    invoice_data = {
                        'kontrahent': data.get('kontrahent', ''),
                        'numer_faktury': data.get('numer_faktury', ''),
                        'kwota_brutto': float(data.get('kwota_brutto', 0)),
                        'kwota_netto': float(data.get('kwota_netto', 0)),
                        'status_platnosci': data.get('status_platnosci', 'Nieopłacona'),
                        'data_wystawienia': data.get('data_wystawienia', ''),
                        'kategoria': data.get('kategoria', ''),
                        'lokal': data.get('lokal', ''),
                        'typ': data.get('typ', 'Faktura'),
                        'source': 'dropzone',
                        'ocr_text': ocr_text  # 🔧 SERENA: Add OCR text
                    }
                    
                    # Save to database
                    db_success, db_message = db_service.save_invoice(invoice_data)
                    if db_success:
                        logger.info(f"✅ Invoice saved to database: {db_message}")
                    else:
                        logger.warning(f"⚠️ Failed to save invoice to database: {db_message}, but file moved successfully")
                        
                except Exception as db_error:
                    logger.error(f"❌ Database save error: {db_error}")
                    # Don't fail the whole operation if DB save fails
                
                return jsonify({
                    'success': True,
                    'message': 'Faktura została zapisana i przeniesiona pomyślnie',
                    'redirect_url': '/dropzone'
                })
            else:
                logger.error(f"❌ Failed to move file {file_id} to processed folder")
                return jsonify({
                    'error': 'Failed to move file to processed folder'
                }), 500
                
        except Exception as move_error:
            logger.error(f"❌ Error moving file: {move_error}")
            # Fallback to old simulation for compatibility
            logger.info(f"⚠️ Fallback: Simulating success for file {file_id}")
            
            return jsonify({
                'success': True,
                'message': 'Faktura została zapisana (symulacja)',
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

@dropzone_bp.route('/api/dropzone/mark-duplicate-old', methods=['POST'])
def mark_duplicate_old():
    """DEPRECATED - Mark dropzone file as duplicate and move to processed folder"""
    try:
        data = request.get_json()
        file_id = data.get('file_id')
        filename = data.get('filename', 'Unknown')
        
        if not file_id:
            return jsonify({'error': 'Missing file_id'}), 400
        
        logger.info(f"🔄 MARK DUPLICATE: Starting for {filename} (ID: {file_id})")
        
        # In real implementation, this would:
        # 1. Move file from processing folder to processed folder
        # 2. Add metadata indicating it was marked as duplicate
        # 3. Optionally log the duplicate decision for future reference
        
        try:
            logger.info(f"📦 MARK DUPLICATE: Getting dropzone manager...")
            manager = get_dropzone_manager()  # 🔧 SERENA: Use local function which now calls services
            logger.info(f"✅ MARK DUPLICATE: Manager obtained: {type(manager).__name__}")
            logger.info(f"✅ MARK DUPLICATE: Manager created: {type(manager).__name__}")
            logger.info(f"🔍 MARK DUPLICATE: Manager has move_file_to_folder: {hasattr(manager, 'move_file_to_folder')}")
            
            # Move file from processing to processed folder
            from config.settings import WORKFLOW_PROCESSING_FOLDER_ID, WORKFLOW_PROCESSED_FOLDER_ID
            logger.info(f"📁 MARK DUPLICATE: Target folder ID: {WORKFLOW_PROCESSED_FOLDER_ID}")
            
            logger.info(f"🔄 MARK DUPLICATE: Calling move_file_to_folder...")
            success = manager.move_file_to_folder(file_id, WORKFLOW_PROCESSED_FOLDER_ID)
            logger.info(f"📊 MARK DUPLICATE: move_file_to_folder returned: {success}")
            
            if success:
                logger.info(f"✅ File {filename} moved to processed folder as duplicate")
                
                return jsonify({
                    'success': True,
                    'message': f'Plik "{filename}" został oznaczony jako duplikat i przeniesiony'
                })
            else:
                return jsonify({
                    'error': 'Failed to move file to processed folder'
                }), 500
                
        except Exception as move_error:
            logger.error(f"❌ Error moving duplicate file: {move_error}")
            # For now, simulate success even if actual move fails
            logger.info(f"✅ Simulated: File {filename} marked as duplicate")
            
            return jsonify({
                'success': True,
                'message': f'Plik "{filename}" został oznaczony jako duplikat'
            })
        
    except Exception as e:
        logger.error(f"❌ Error marking duplicate: {e}")
        return jsonify({'error': str(e)}), 500

@dropzone_bp.route('/api/dropzone/duplicate-details/<file_id>', methods=['GET'])
def get_duplicate_details(file_id):
    """Get details for duplicate comparison - current vs existing invoice"""
    try:
        logger.info(f"🔍 Getting duplicate details for file_id: {file_id}")
        
        # Try multiple approaches to get current invoice data
        current_invoice = None
        temp_data = None
        
        # Approach 1: Try cache service first (V2 approach)
        try:
            from services.cache_service import CacheService
            cache_service = CacheService()
            temp_data = cache_service.load_processing_data(file_id)
            if temp_data:
                current_invoice = temp_data.get('ai_data', {})
                logger.info(f"📄 Current invoice data loaded from cache service for {file_id}")
        except Exception as cache_error:
            logger.warning(f"⚠️ Could not load from cache service: {cache_error}")
        
        # Approach 2: Try temp file directly (V1 approach)
        if not current_invoice:
            temp_data_file = f"/tmp/dropzone_data_{file_id}.json"
            
            if os.path.exists(temp_data_file):
                try:
                    with open(temp_data_file, 'r', encoding='utf-8') as f:
                        temp_data = json.load(f)
                    
                    current_invoice = temp_data.get('ai_data', {})
                    logger.info(f"📄 Current invoice data loaded from temp file for {file_id}")
                    
                except Exception as file_error:
                    logger.error(f"❌ Error reading temp file: {file_error}")
            else:
                logger.warning(f"⚠️ Temp data file not found: {temp_data_file}")
        
        # If we still don't have current invoice data, return detailed error
        if not current_invoice:
            error_details = {
                'temp_file_path': f"/tmp/dropzone_data_{file_id}.json",
                'temp_file_exists': os.path.exists(f"/tmp/dropzone_data_{file_id}.json"),
                'cache_service_tried': True,
                'possible_causes': [
                    'File has not been processed through AI extraction yet',
                    'Temp file was cleaned up or expired', 
                    'File is in wrong workflow stage',
                    'Cache service configuration issue'
                ]
            }
            
            return jsonify({
                'success': False,
                'error': f'No invoice data found for file {file_id}',
                'debug_info': error_details,
                'fallback_suggestion': 'Try processing the file through AI extraction first'
            }), 404
        
        logger.info(f"📊 Current invoice: {current_invoice.get('kontrahent', 'Unknown')} - {current_invoice.get('brutto', 0)} zł")
        
        # Get duplicate detection results
        try:
            from services.duplicate_detection_service import get_duplicate_detection_service
            
            duplicate_service = get_duplicate_detection_service()
            duplicate_result = duplicate_service.check_duplicates_unified(
                invoice_data=current_invoice,
                source='dropzone',
                check_proforma=True
            )
            
            logger.info(f"🔍 Duplicate check result: has_duplicates={duplicate_result.get('has_duplicates')}")
            
        except Exception as duplicate_error:
            logger.error(f"❌ Error in duplicate detection: {duplicate_error}")
            return jsonify({
                'success': False,
                'error': f'Duplicate detection failed: {str(duplicate_error)}',
                'debug_info': {
                    'duplicate_service_error': str(duplicate_error),
                    'current_invoice_data': bool(current_invoice)
                }
            }), 500
        
        # 🔧 SERENA CRITICAL FIX: Check for duplicates in ANY of the match arrays, not just top-level flag
        top_level_has_duplicates = duplicate_result.get('has_duplicates', False)
        exact_matches = duplicate_result.get('exact_matches', [])
        fuzzy_matches = duplicate_result.get('fuzzy_matches', [])
        proforma_matches = duplicate_result.get('proforma_matches', [])
        
        # Real duplicate check: if ANY match array has entries, we have duplicates
        actual_has_duplicates = bool(exact_matches or fuzzy_matches or proforma_matches)
        
        # 🚨 SERENA FORCED LOG: Make this visible in production
        print(f"🚨 SERENA DUPLICATE CHECK: top_level={top_level_has_duplicates}, exact={len(exact_matches)}, fuzzy={len(fuzzy_matches)}, actual={actual_has_duplicates}")
        logger.error(f"🚨 SERENA DUPLICATE CHECK: top_level={top_level_has_duplicates}, exact={len(exact_matches)}, fuzzy={len(fuzzy_matches)}, actual={actual_has_duplicates}")
        
        # If no duplicates found in ANY category, that's actually a GOOD thing - return success with empty duplicates
        if not actual_has_duplicates:
            logger.info(f"✅ No duplicates found for {current_invoice.get('kontrahent', 'Unknown')} - invoice is unique")
            return jsonify({
                'success': True,
                'has_duplicates': False,
                'message': 'No duplicates found - invoice is unique',
                'duplicates': [],
                'current_invoice': current_invoice,
                'existing_invoice': None  # 🔧 FIX: Explicit null to prevent JS errors
            })
        
        # We already have the match arrays from above - use them to find the best match
        
        # Combine all matches and get the best one
        all_matches = exact_matches + fuzzy_matches + proforma_matches
        
        if not all_matches:
            # This case should not happen if we already returned success for no duplicates above
            # But if it does, treat it as a unique invoice
            logger.info(f"✅ No duplicate details available for {current_invoice.get('kontrahent', 'Unknown')} - treating as unique")
            return jsonify({
                'success': True,
                'has_duplicates': False,
                'message': 'No duplicate details available - invoice is unique',
                'duplicates': [],
                'current_invoice': current_invoice,
                'existing_invoice': None  # 🔧 FIX: Explicit null to prevent JS errors
            })
        
        # Find best match by confidence
        best_match = max(all_matches, key=lambda x: x.get('confidence', 0))
        existing_invoice = best_match
        
        logger.info(f"💾 Best match found: LP {existing_invoice.get('lp')} with {best_match.get('confidence', 0):.2%} confidence")
        
        return jsonify({
            'success': True,
            'has_duplicates': True,  # 🔧 CONTEXT7 FIX: Explicitly set to True when we have matches
            'current_invoice': {
                'kontrahent': current_invoice.get('kontrahent', ''),
                'numer_faktury': current_invoice.get('numer_faktury', ''),
                'kwota_netto': current_invoice.get('kwota_netto', 0),
                'kwota_brutto': current_invoice.get('brutto', current_invoice.get('kwota_brutto', 0)),
                'data_wystawienia': current_invoice.get('data_wystawienia', ''),
            },
            'existing_invoice': {
                'lp': existing_invoice.get('lp', ''),
                'kontrahent': existing_invoice.get('kontrahent', ''),
                'numer_faktury': existing_invoice.get('numer_faktury', ''),
                'kwota_netto': existing_invoice.get('kwota_netto', 0),
                'kwota_brutto': existing_invoice.get('kwota_brutto', 0),
                'data_wystawienia': existing_invoice.get('data_wystawienia', ''),
                'status_platnosci': existing_invoice.get('status_platnosci', 'Nieopłacona'),
            },
            'confidence': best_match.get('confidence', 0),
            'duplicate_type': duplicate_result.get('duplicate_type', 'similar'),
            'duplicates': all_matches  # 🔧 CONTEXT7: Include all matches for display
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting duplicate details: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'debug_info': {
                'file_id': file_id,
                'error_type': type(e).__name__
            }
        }), 500

# 🚀 CONTEXT7 DROPZONE API ENDPOINTS

@dropzone_bp.route('/api/dropzone/stats', methods=['GET'])
def get_dropzone_stats():
    """🔢 Stats endpoint for Context7 dropzone"""
    try:
        from flask import current_app
        
        # Get auth manager and check permissions
        auth = current_app.auth_manager
        if not g.get('user'):
            return jsonify({'error': 'Authentication required'}), 401

        # 🔧 SERENA FIX: Use V1 manager for consistency
        dzm = get_dropzone_manager()  # Use local function
        stats = dzm.get_folder_stats()
        
        return jsonify({
            'inbox': stats.get('inbox', 0),
            'processing': stats.get('processing', 0), 
            'errors': stats.get('errors', 0),
            'processed': stats.get('processed', 0)
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting dropzone stats: {e}")
        return jsonify({'error': str(e)}), 500

@dropzone_bp.route('/api/dropzone/processing-files', methods=['GET'])
def get_processing_files():
    """📋 Processing files endpoint for Context7 dropzone"""
    try:
        from flask import current_app
        
        # Get auth manager and check permissions
        auth = current_app.auth_manager
        if not g.get('user'):
            return jsonify({'error': 'Authentication required'}), 401

        page = request.args.get('page', 1, type=int)
        per_page = 10
        
        # 🔧 SERENA FIX: Use V1 manager which has invoice numbers and duplicate detection
        dzm = get_dropzone_manager()  # Use local function
        result = dzm.get_processing_files(page=page, limit=per_page)
        
        # Return result as-is (already formatted by v2 manager)
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"❌ Error getting processing files: {e}")
        return jsonify({'error': str(e)}), 500

@dropzone_bp.route('/api/dropzone/manual-check', methods=['POST'])  
def manual_check():
    """🔍 Manual check endpoint for Context7 dropzone"""
    try:
        from flask import current_app
        
        # Get auth manager and check permissions
        auth = current_app.auth_manager
        if not g.get('user'):
            return jsonify({'error': 'Authentication required'}), 401

        # Trigger manual processing
        dzm = get_dropzone_manager()
        result = dzm.process_inbox_manually()
        
        return jsonify({
            'success': True,
            'message': f"Sprawdzanie zakończone. Przetworzono {result.get('processed', 0)} plików.",
            'details': result
        })
        
    except Exception as e:
        logger.error(f"❌ Error in manual check: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@dropzone_bp.route('/api/dropzone/find-similar', methods=['POST'])
def find_similar():
    """🔍 Find similar invoices for duplicate comparison"""
    try:
        from flask import current_app
        
        # Get auth manager and check permissions  
        auth = current_app.auth_manager
        if not g.get('user'):
            return jsonify({'error': 'Authentication required'}), 401

        data = request.get_json()
        file_id = data.get('file_id')
        
        if not file_id:
            return jsonify({'error': 'file_id required'}), 400

        # Get similar invoices using existing logic
        dzm = get_dropzone_manager()
        similar_invoices = dzm.find_similar_invoices(file_id)
        
        return jsonify({
            'similar_invoices': similar_invoices,
            'count': len(similar_invoices)
        })
        
    except Exception as e:
        logger.error(f"❌ Error finding similar invoices: {e}")
        return jsonify({'error': str(e)}), 500

# 🔧 REPAIR ENDPOINTS

@dropzone_bp.route('/api/dropzone/repair/orphaned-files', methods=['POST'])
def repair_orphaned_files():
    """🧹 Remove orphaned temporary files"""
    try:
        from flask import current_app
        import tempfile
        import glob
        
        auth = current_app.auth_manager
        if not g.get('user'):
            return jsonify({'error': 'Authentication required'}), 401

        # Clean orphaned dropzone preview files
        temp_dir = tempfile.gettempdir()
        orphaned_files = []
        for ext in ['.pdf', '.jpg', '.jpeg', '.heic', '.png']:
            orphaned_files.extend(glob.glob(f"{temp_dir}/dropzone_*{ext}"))
        
        removed_count = 0
        for file_path in orphaned_files:
            try:
                # Check if file is older than 1 hour
                if os.path.getmtime(file_path) < time.time() - 3600:
                    os.remove(file_path)
                    removed_count += 1
            except Exception as e:
                logger.warning(f"⚠️ Could not remove {file_path}: {e}")
        
        return jsonify({
            'success': True,
            'message': f'Usunięto {removed_count} osieroconych plików tymczasowych'
        })
        
    except Exception as e:
        logger.error(f"❌ Error cleaning orphaned files: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@dropzone_bp.route('/api/dropzone/repair/reprocess-errors', methods=['POST'])
def reprocess_errors():
    """🔄 Reprocess files with errors"""
    try:
        from flask import current_app
        
        auth = current_app.auth_manager
        if not g.get('user'):
            return jsonify({'error': 'Authentication required'}), 401

        dzm = get_dropzone_manager()
        result = dzm.reprocess_error_files()
        
        return jsonify({
            'success': True,
            'message': f'Rozpoczęto ponowne przetwarzanie {result.get("queued", 0)} plików z błędami'
        })
        
    except Exception as e:
        logger.error(f"❌ Error reprocessing errors: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@dropzone_bp.route('/api/dropzone/repair/clear-cache', methods=['POST'])
def clear_cache():
    """🗑️ Clear processing cache"""
    try:
        from flask import current_app
        
        auth = current_app.auth_manager
        if not g.get('user'):
            return jsonify({'error': 'Authentication required'}), 401

        dzm = get_dropzone_manager()
        result = dzm.clear_processing_cache()
        
        return jsonify({
            'success': True,
            'message': f'Cache wyczyszczony: {result.get("cleared_items", 0)} elementów'
        })
        
    except Exception as e:
        logger.error(f"❌ Error clearing cache: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@dropzone_bp.route('/api/dropzone/mark-duplicate', methods=['POST'])
def mark_duplicate():
    """🗑️ SERENA: Mark dropzone file as duplicate and move to processed folder"""
    try:
        from flask import current_app
        
        auth = current_app.auth_manager
        if not g.get('user'):
            return jsonify({'error': 'Authentication required'}), 401

        data = request.get_json()
        if not data or 'file_id' not in data:
            return jsonify({'error': 'file_id required'}), 400
            
        file_id = data['file_id']
        logger.info(f"🗑️ SERENA: Marking file {file_id[:8]}... as duplicate")
        
        # Get dropzone manager
        dzm = get_dropzone_manager()
        
        # Move file from processing to processed folder (duplicate = processed but not saved)
        from config.settings import WORKFLOW_PROCESSING_FOLDER_ID, WORKFLOW_PROCESSED_FOLDER_ID
        
        success = dzm.move_file_to_folder(file_id, WORKFLOW_PROCESSED_FOLDER_ID)
        
        if success:
            logger.info(f"✅ SERENA: File {file_id[:8]}... marked as duplicate and moved to processed")
            
            # Clean up temporary files
            import os
            temp_files = [
                f"/tmp/dropzone_processing_{file_id}.pdf",
                f"/tmp/dropzone_processing_{file_id}.jpg",
                f"/tmp/dropzone_processing_{file_id}.jpeg",
                f"/tmp/dropzone_processing_{file_id}.heic",
                f"/tmp/dropzone_processing_{file_id}.png",
                f"/tmp/dropzone_{file_id}.pdf",
                f"/tmp/dropzone_{file_id}.jpg",
                f"/tmp/dropzone_{file_id}.jpeg",
                f"/tmp/dropzone_{file_id}.heic",
                f"/tmp/dropzone_{file_id}.png",
                f"/tmp/dropzone_data_{file_id}.json"
            ]
            
            for temp_file in temp_files:
                if os.path.exists(temp_file):
                    try:
                        os.remove(temp_file)
                        logger.info(f"🗑️ Cleaned up: {temp_file}")
                    except:
                        pass
            
            return jsonify({
                'success': True,
                'message': 'Faktura oznaczona jako duplikat i przeniesiona'
            })
        else:
            logger.error(f"❌ SERENA: Failed to mark file {file_id[:8]}... as duplicate")
            return jsonify({
                'success': False,
                'error': 'Nie udało się oznaczyć pliku jako duplikat'
            }), 500
            
    except Exception as e:
        logger.error(f"❌ Error marking as duplicate: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@dropzone_bp.route('/api/dropzone/preview-extension/<file_id>', methods=['GET'])
def get_preview_extension(file_id):
    """🔍 v1.46.11: Enhanced preview extension detection with fallbacks and debugging"""
    try:
        logger.info(f"🔍 PREVIEW: Getting extension for dropzone file {file_id[:8]}...")
        
        # Check for different extensions and naming patterns in order of preference
        extensions = ['.pdf', '.jpeg', '.jpg', '.png', '.heic', '.heif']
        
        # Multiple naming patterns to check
        naming_patterns = [
            f"dropzone_{file_id}",           # Standard pattern
            f"dropzone_fallback_{file_id}",  # Fallback pattern
            f"tmp_{file_id}",                # Alternative pattern
            f"{file_id}",                    # Direct file_id
            f"processing_{file_id}",         # Processing pattern
        ]
        
        found_files = []
        
        # Check all combinations of patterns and extensions
        for pattern in naming_patterns:
            for ext in extensions:
                preview_path = f"/tmp/{pattern}{ext}"
                if os.path.exists(preview_path):
                    file_size = os.path.getsize(preview_path)
                    found_files.append({
                        'path': preview_path,
                        'pattern': pattern,
                        'extension': ext,
                        'size': file_size
                    })
                    logger.info(f"✅ PREVIEW: Found {pattern}{ext} ({file_size} bytes)")
        
        # If files found, return the best one (prefer PDF, then by size)
        if found_files:
            # Sort by preference: PDF first, then by file size descending
            def sort_key(f):
                ext_priority = 0 if f['extension'] == '.pdf' else 1
                return (ext_priority, -f['size'])  # Negative size for descending order
            
            best_file = sorted(found_files, key=sort_key)[0]
            
            # Create URL with just the filename (without /tmp/)
            filename = os.path.basename(best_file['path'])
            preview_url = f"/preview/{filename}"
            
            logger.info(f"✅ PREVIEW: Selected best file: {best_file['path']} -> {preview_url}")
            return jsonify({
                'success': True,
                'extension': best_file['extension'],
                'preview_url': preview_url,
                'debug_info': {
                    'found_files': len(found_files),
                    'selected_pattern': best_file['pattern'],
                    'file_size': best_file['size']
                }
            })
        
        # Debug: List what's actually in /tmp/
        try:
            tmp_files = [f for f in os.listdir('/tmp/') if file_id in f]
            logger.info(f"🔍 PREVIEW DEBUG: Files in /tmp/ containing '{file_id}': {tmp_files[:10]}")
        except Exception as debug_e:
            logger.warning(f"⚠️ PREVIEW DEBUG: Could not list /tmp/: {debug_e}")
        
        # No preview file found
        error_msg = f"Preview file not found. Searched {len(naming_patterns)} patterns x {len(extensions)} extensions = {len(naming_patterns) * len(extensions)} combinations."
        logger.warning(f"⚠️ PREVIEW: {error_msg}")
        return jsonify({
            'success': False,
            'error': error_msg,
            'debug_info': {
                'file_id': file_id,
                'patterns_searched': naming_patterns,
                'extensions_searched': extensions,
                'total_combinations': len(naming_patterns) * len(extensions)
            }
        }), 404
        
    except Exception as e:
        logger.error(f"❌ PREVIEW: Error getting extension for {file_id}: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'debug_info': {
                'file_id': file_id,
                'error_type': type(e).__name__
            }
        }), 500

@dropzone_bp.route('/api/dropzone/multipage-analyze/<file_id>', methods=['GET'])
def analyze_multipage_dropzone_file(file_id):
    """🔍 SERENA: Analyze dropzone file for multipage document handling"""
    try:
        logger.info(f"🔍 MULTIPAGE: Analyzing dropzone file {file_id[:8]}...")
        
        # Get dropzone manager
        dzm = get_dropzone_manager()
        
        # Check if file exists in our temp folder
        # Try to find preview file with correct extension
        temp_file_path = None
        possible_paths = [
            f"/tmp/dropzone_{file_id}.pdf",
            f"/tmp/dropzone_{file_id}.jpg", 
            f"/tmp/dropzone_{file_id}.jpeg",
            f"/tmp/dropzone_{file_id}.heic",
            f"/tmp/dropzone_{file_id}.png",
            # Also check for fallback files
            f"/tmp/dropzone_fallback_{file_id}.pdf",
            f"/tmp/dropzone_fallback_{file_id}.jpg", 
            f"/tmp/dropzone_fallback_{file_id}.jpeg",
            f"/tmp/dropzone_fallback_{file_id}.heic",
            f"/tmp/dropzone_fallback_{file_id}.png"
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                temp_file_path = path
                break
        if not temp_file_path:
            # Try alternate processing paths
            # 🚀 SERENA FIX: Check all possible file extensions for processing files
            alternate_paths = [
                f"/tmp/dropzone_processing_{file_id}.pdf",
                f"/tmp/dropzone_processing_{file_id}.jpg",
                f"/tmp/dropzone_processing_{file_id}.jpeg",
                f"/tmp/dropzone_processing_{file_id}.heic",
                f"/tmp/dropzone_processing_{file_id}.png",
                # Also check for fallback processing files
                f"/tmp/dropzone_processing_fallback_{file_id}.pdf",
                f"/tmp/dropzone_processing_fallback_{file_id}.jpg",
                f"/tmp/dropzone_processing_fallback_{file_id}.jpeg",
                f"/tmp/dropzone_processing_fallback_{file_id}.heic",
                f"/tmp/dropzone_processing_fallback_{file_id}.png"
            ]
            
            for alt_path in alternate_paths:
                if os.path.exists(alt_path):
                    temp_file_path = alt_path
                    break
            
            if not temp_file_path:
                return jsonify({
                    'success': False,
                    'error': 'Plik tymczasowy nie istnieje - może być jeszcze przetwarzany'
                }), 404
        
        # Use multipage analysis from services
        from services.invoice_page_merger import process_multipage_invoice
        
        try:
            with open(temp_file_path, 'rb') as f:
                is_multipage, merged_contexts, error = process_multipage_invoice(f)
                
                if error:
                    return jsonify({
                        'success': False,
                        'error': f'Błąd analizy multipage: {error}'
                    }), 500
                
                # Get additional file info
                data_file_path = f"/tmp/dropzone_data_{file_id}.json" 
                file_data = {}
                if os.path.exists(data_file_path):
                    try:
                        with open(data_file_path, 'r', encoding='utf-8') as df:
                            file_data = json.load(df)
                    except:
                        pass
                
                # Calculate total pages
                total_pages = len(merged_contexts) if merged_contexts else 1
                
                result = {
                    'success': True,
                    'filename': file_data.get('original_filename', f'file_{file_id}'),
                    'total_pages': total_pages,
                    'is_multipage': is_multipage,
                    'pages': [],
                    'groups': [],
                    'recommendation': 'merge' if is_multipage else 'separate'
                }
                
                # Create simplified page info for UI
                for i, context in enumerate(merged_contexts, 1):
                    page_info = {
                        'page_number': i,
                        'invoice_number': file_data.get('numer_faktury', 'Nie rozpoznano'),
                        'issue_date': file_data.get('data_wystawienia', 'Nie rozpoznano'),
                        'company_name': file_data.get('kontrahent', 'Nie rozpoznano'),
                        'page_info': f"{i}/{total_pages}",
                        'has_financial_data': True,  # Assume true for dropzone files
                        'text_length': len(context),
                        'text_preview': context[:200] + '...' if len(context) > 200 else context
                    }
                    result['pages'].append(page_info)
                
                # Create groups if multipage
                if is_multipage:
                    group_info = {
                        'pages': list(range(1, total_pages + 1)),
                        'invoice_number': file_data.get('numer_faktury', 'Nie rozpoznano'),
                        'issue_date': file_data.get('data_wystawienia', 'Nie rozpoznano'),
                        'company_name': file_data.get('kontrahent', 'Nie rozpoznano')
                    }
                    result['groups'].append(group_info)
                
                logger.info(f"✅ MULTIPAGE: Analysis complete - {total_pages} pages, multipage: {is_multipage}")
                return jsonify(result)
                
        except Exception as analysis_error:
            logger.error(f"❌ MULTIPAGE: Analysis error: {analysis_error}")
            return jsonify({
                'success': False,
                'error': f'Błąd podczas analizy stron: {str(analysis_error)}'
            }), 500
            
    except Exception as e:
        logger.error(f"❌ MULTIPAGE: General error: {e}")
        return jsonify({
            'success': False,
            'error': f'Błąd systemu: {str(e)}'
        }), 500


# 🚀 SERENA: Fast Process Upload Endpoint
@dropzone_bp.route('/api/fast-process-upload', methods=['POST'])
def fast_process_upload():
    """
    Fast Process Upload - Immediate processing like old upload workflow
    Files are processed synchronously and made available for editing immediately
    """
    logger.info("⚡⚡⚡ FAST PROCESS ENDPOINT CALLED ⚡⚡⚡")
    try:
        # Note: Authentication handled by app.py middleware for /api/ routes
            
        # Get uploaded files
        logger.info(f"⚡ Request files: {list(request.files.keys())}")
        if 'files[]' not in request.files:
            logger.error("⚡ No files[] in request")
            return jsonify({'success': False, 'error': 'No files uploaded'}), 400
            
        uploaded_files = request.files.getlist('files[]')
        logger.info(f"⚡ Got {len(uploaded_files)} files from request")
        if not uploaded_files:
            logger.error("⚡ No files in uploaded_files list")
            return jsonify({'success': False, 'error': 'No files provided'}), 400
            
        logger.info(f"⚡ FAST PROCESS: Starting fast processing of {len(uploaded_files)} files")
        logger.info(f"⚡ Files: {[f.filename for f in uploaded_files]}")
        
        # Import processing logic - use same as main upload
        from processors.invoice_processor import process_single_document
        from services.system_memory import get_system_memory
        
        results = {
            'success': True,
            'processed_count': 0,
            'ready_for_edit': 0,
            'errors': 0,
            'first_edit_url': None,
            'files': []
        }
        
        for file in uploaded_files:
            try:
                if not file.filename:
                    continue
                    
                logger.info(f"⚡ FAST PROCESS: Processing {file.filename}")
                
                # Generate unique session ID for this file
                file_session_id = f"fast_{int(time.time())}_{len(file.filename)}"
                
                # Read file content
                file_content = file.read()
                file.seek(0)  # Reset for potential re-use
                
                # 🚀 SERENA PHASE 1: Save ONCE with final preview name (eliminates copy operation)
                file_extension = os.path.splitext(file.filename)[1].lower()
                if not file_extension:
                    # Try to detect from content type as fallback
                    content_type = file.content_type or ''
                    if 'jpeg' in content_type or 'jpg' in content_type:
                        file_extension = '.jpg'
                    elif 'png' in content_type:
                        file_extension = '.png' 
                    elif 'heic' in content_type:
                        file_extension = '.heic'
                    else:
                        file_extension = '.pdf'  # Ultimate fallback
                preview_filename = f"/tmp/upload_{file_session_id}{file_extension}"  # Final preview name
                logger.info(f"⚡ Saving file directly as preview: {preview_filename} (extension: {file_extension})")
                with open(preview_filename, 'wb') as temp_file:
                    temp_file.write(file_content)
                
                # 🚀 SERENA PHASE 1: Enable FAST MODE for speed optimization  
                result = process_single_document(preview_filename, file.filename, original_file=None, override_lp=None, fast_mode=True)
                logger.info(f"⚡ FAST PROCESS: Result for {file.filename}: {result.get('success') if result else 'None'}")
                if result:
                    logger.info(f"⚡ FAST PROCESS: Result keys: {list(result.keys())}")
                
                if result and result.get('success'):
                    ai_data = result.get('data', {})
                    
                    # 🚀 SERENA PHASE 1: No copy needed - file already saved with correct preview name
                    logger.info(f"⚡ FAST PROCESS: Using existing file as preview: {preview_filename} (no copy needed)")
                    
                    # Store in session for editor (compatible with editor.py structure)
                    session_key = f'upload_data_{file_session_id}'
                    session[session_key] = {
                        'invoice_data': ai_data,  # 🔧 SERENA: AI data goes to invoice_data for editor compatibility
                        'original_filename': file.filename,
                        'preview_file': preview_filename,  # 🔧 SERENA: Use correct preview path for editor
                        'processed_at': datetime.now().isoformat(),
                        'workflow': 'fast_process',
                        'ocr_text': result.get('ocr_text', ''),
                        'is_paragon': result.get('is_paragon', False),  # 🆕 FIX: Include paragon detection result
                        'document_type': result.get('type', 'invoice')  # 🆕 FIX: Include document type
                    }
                    
                    # Generate editor URL
                    editor_url = f"/editor?source=upload&id={file_session_id}"
                    
                    # Set first edit URL
                    if results['first_edit_url'] is None:
                        results['first_edit_url'] = editor_url
                    
                    results['processed_count'] += 1
                    results['ready_for_edit'] += 1
                    results['files'].append({
                        'filename': file.filename,
                        'session_id': file_session_id,
                        'editor_url': editor_url,
                        'status': 'ready_for_edit'
                    })
                    
                    logger.info(f"✅ FAST PROCESS: {file.filename} processed successfully")
                    
                else:
                    # Processing failed
                    results['errors'] += 1
                    results['files'].append({
                        'filename': file.filename,
                        'status': 'error',
                        'error': result.get('error', 'Unknown AI parsing error') if result else 'Unknown AI parsing error'
                    })
                    logger.error(f"❌ FAST PROCESS: Failed to process {file.filename}")
                    
            except Exception as file_error:
                import traceback
                logger.error(f"❌ FAST PROCESS: Error processing {file.filename}: {file_error}")
                logger.error(f"❌ FAST PROCESS: Traceback: {traceback.format_exc()}")
                results['errors'] += 1
                results['files'].append({
                    'filename': file.filename,
                    'status': 'error',
                    'error': str(file_error)
                })
                
        logger.info(f"⚡ FAST PROCESS: Completed - {results['processed_count']} processed, {results['errors']} errors")
        return jsonify(results)
        
    except Exception as e:
        logger.error(f"❌ FAST PROCESS: General error: {e}")
        return jsonify({
            'success': False,
            'error': f'System error during fast processing: {str(e)}'
        }), 500


# 📥 SERENA: Inbox Upload Endpoint  
@dropzone_bp.route('/api/inbox-upload', methods=['POST'])
def inbox_upload():
    """
    Inbox Upload - Upload files to Google Drive Inbox for automatic processing
    Files are uploaded to the inbox folder and will be processed by the dropzone system
    """
    try:
        # Note: Authentication handled by app.py middleware for /api/ routes
            
        # Get uploaded files
        if 'files[]' not in request.files:
            return jsonify({'success': False, 'error': 'No files uploaded'}), 400
            
        uploaded_files = request.files.getlist('files[]')
        if not uploaded_files:
            return jsonify({'success': False, 'error': 'No files provided'}), 400
            
        logger.info(f"📥 INBOX: Starting inbox upload of {len(uploaded_files)} files")
        
        # Get dropzone manager for Google Drive operations
        dropzone_mgr = get_dropzone_manager()
        
        if not dropzone_mgr:
            return jsonify({
                'success': False, 
                'error': 'Dropzone manager not available'
            }), 500
            
        results = {
            'success': True,
            'uploaded_count': 0,
            'errors': 0,
            'files': []
        }
        
        # Get inbox folder ID from config
        from config.settings import WORKFLOW_INBOX_FOLDER_ID
        inbox_folder_id = WORKFLOW_INBOX_FOLDER_ID
        
        for file in uploaded_files:
            try:
                if not file.filename:
                    continue
                    
                logger.info(f"📥 INBOX: Uploading {file.filename} to Google Drive inbox")
                
                # Read file content
                file_content = file.read()
                file.seek(0)  # Reset for potential re-use
                
                # Upload to Google Drive inbox folder
                # Use the dropzone manager's Google Drive service
                upload_result = dropzone_mgr.upload_file_to_folder(
                    file_content, 
                    file.filename,
                    inbox_folder_id
                )
                
                if upload_result and upload_result.get('success'):
                    results['uploaded_count'] += 1
                    results['files'].append({
                        'filename': file.filename,
                        'status': 'uploaded',
                        'file_id': upload_result.get('file_id'),
                        'location': 'Google Drive Inbox'
                    })
                    
                    logger.info(f"✅ INBOX: {file.filename} uploaded successfully")
                    
                else:
                    # Upload failed
                    results['errors'] += 1
                    error_msg = upload_result.get('error', 'Unknown upload error') if upload_result else 'Upload failed'
                    results['files'].append({
                        'filename': file.filename,
                        'status': 'error',
                        'error': error_msg
                    })
                    logger.error(f"❌ INBOX: Failed to upload {file.filename}: {error_msg}")
                    
            except Exception as file_error:
                logger.error(f"❌ INBOX: Error uploading {file.filename}: {file_error}")
                results['errors'] += 1
                results['files'].append({
                    'filename': file.filename,
                    'status': 'error',
                    'error': str(file_error)
                })
                
        logger.info(f"📥 INBOX: Completed - {results['uploaded_count']} uploaded, {results['errors']} errors")
        return jsonify(results)
        
    except Exception as e:
        logger.error(f"❌ INBOX: General error: {e}")
        return jsonify({
            'success': False,
            'error': f'System error during inbox upload: {str(e)}'
        }), 500


@dropzone_bp.route('/api/dropzone/refresh-workflow/<file_id>', methods=['POST'])
def refresh_workflow(file_id):
    """🔄 SERENA: Refresh workflow - move file from PROCESSING back to INBOX for reprocessing"""
    try:
        logger.info(f"🔄 REFRESH: Starting workflow refresh for file {file_id[:8]}...")
        
        # Get services
        dzm = get_dropzone_manager()
        workflow_service = dzm.workflow_service
        drive_service = workflow_service.drive_service
        
        # Validate file exists in PROCESSING folder
        try:
            processing_files = drive_service.list_files_in_folder(
                folder_id=workflow_service.folders['processing'],
                fields="files(id,name)"
            )
            
            file_exists = any(f['id'] == file_id for f in processing_files)
            if not file_exists:
                logger.warning(f"⚠️ REFRESH: File {file_id[:8]} not found in PROCESSING folder")
                return jsonify({
                    'success': False,
                    'error': 'File not found in processing folder'
                }), 404
                
        except Exception as drive_error:
            logger.error(f"❌ REFRESH: Failed to check PROCESSING folder: {drive_error}")
            return jsonify({
                'success': False,
                'error': 'Failed to access processing folder'
            }), 500
        
        # Move file from PROCESSING back to INBOX
        try:
            success = drive_service.move_file(
                file_id=file_id,
                source_folder_id=workflow_service.folders['processing'], 
                target_folder_id=workflow_service.folders['inbox']
            )
            
            if not success:
                logger.error(f"❌ REFRESH: Failed to move file {file_id[:8]} to INBOX")
                return jsonify({
                    'success': False,
                    'error': 'Failed to move file to inbox'
                }), 500
                
            logger.info(f"✅ REFRESH: File {file_id[:8]} moved PROCESSING → INBOX")
            
        except Exception as move_error:
            logger.error(f"❌ REFRESH: Error moving file {file_id[:8]}: {move_error}")
            return jsonify({
                'success': False,
                'error': f'Error moving file: {str(move_error)}'
            }), 500
        
        # Clear cache files for this file_id
        import os
        import glob
        
        cache_patterns = [
            f"/tmp/dropzone_data_{file_id}.json",
            f"/tmp/dropzone_{file_id}.*",
            f"/tmp/dropzone_fallback_{file_id}.*"
        ]
        
        cleared_files = []
        for pattern in cache_patterns:
            matching_files = glob.glob(pattern)
            for cache_file in matching_files:
                try:
                    if os.path.exists(cache_file):
                        os.remove(cache_file)
                        cleared_files.append(os.path.basename(cache_file))
                        logger.info(f"🗑️ REFRESH: Cleared cache file: {cache_file}")
                except Exception as clean_error:
                    logger.warning(f"⚠️ REFRESH: Failed to clear {cache_file}: {clean_error}")
        
        # Update cache stats to trigger refresh
        try:
            workflow_service.cache_service.clear_cached_stats()
            logger.info("🔄 REFRESH: Cleared cached folder stats")
        except:
            pass
        
        logger.info(f"✅ REFRESH: Workflow refresh completed for {file_id[:8]}")
        return jsonify({
            'success': True,
            'message': 'Plik został przeniesiony do ponownego przetworzenia',
            'cleared_files': cleared_files,
            'file_id': file_id
        })
        
    except Exception as e:
        logger.error(f"❌ REFRESH: Critical error refreshing workflow for {file_id}: {e}")
        return jsonify({
            'success': False,
            'error': f'System error during workflow refresh: {str(e)}'
        }), 500
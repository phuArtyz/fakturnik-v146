#!/usr/bin/env python3
# 🎯 UNIFIED EDITOR BLUEPRINT - Universal editor for all sources
# Handles: upload, dropzone, edit existing

import os
import json
import time
import logging
from datetime import datetime
from flask import Blueprint, request, render_template, jsonify, session, redirect, url_for

# Configuration
from config.settings import UPLOAD_FOLDER, LOKALE, KATEGORIE, TYP_DOKUMENTU_OPTIONS

# Services
from services.system_memory import get_system_memory
from services.system_database_service import get_database_service

# Create blueprint
editor_bp = Blueprint('editor', __name__)

# Access auth manager from Flask app
from flask import current_app, g

def get_auth_manager():
    return current_app.auth_manager

logger = logging.getLogger(__name__)

@editor_bp.route('/dropzone-context7')
def dropzone_context7():
    """🚀 Context7 Enhanced Dropzone Dashboard"""
    try:
        return render_template('dropzone_dashboard_context7.html')
    except Exception as e:
        logger.error(f"❌ Error loading Context7 dropzone: {e}")
        return render_template('error.html', error="Błąd ładowania dropzone dashboard"), 500

@editor_bp.route('/advance-migration')
def advance_migration():
    """🚀 SERENA: Advance Payment Migration Interface"""
    auth = get_auth_manager()
    if not g.get('user'):
        return redirect(url_for('auth.login'))
    
    # Only admins should access migration tools
    if not auth.has_permission('admin_access'):
        from flask import flash
        flash('Brak uprawnień do narzędzi migracji.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    try:
        return render_template('advance_migration.html')
    except Exception as e:
        logger.error(f"❌ Error loading advance migration: {e}")
        return render_template('error.html', error="Błąd ładowania narzędzi migracji"), 500

@editor_bp.route('/editor')
def unified_editor():
    """
    Universal editor - handles all sources
    Usage:
    - /editor?source=upload&id=xyz     (after upload)
    - /editor?source=dropzone&id=xyz   (from folder watcher)
    - /editor?source=edit&id=123       (edit existing)
    """
    auth = get_auth_manager()
    if not g.get('user'):
        return redirect(url_for('auth.login'))
    
    # Basic permission check - users need to be able to edit invoices
    source = request.args.get('source', 'upload')
    if source == 'edit' and not auth.has_permission('edit_invoices'):
        from flask import flash
        flash('Brak uprawnień do edytowania faktur.', 'danger')
        return redirect(url_for('main.dashboard'))
    elif source in ['upload', 'dropzone'] and not auth.has_permission('add_invoices'):
        from flask import flash
        flash('Brak uprawnień do dodawania faktur.', 'danger')
        return redirect(url_for('main.dashboard'))
    # Get source and ID from query params
    source = request.args.get('source', 'upload')
    item_id = request.args.get('id', '')
    
    logger.info(f"🎯 Unified Editor: source={source}, id={item_id}")
    
    # Load system data
    memory = get_system_memory()
    
    # ✅ PRODUCTION: Use hybrid lokale (JSON + SQLite) - combines CENTRALA + new locations
    # Zachowuje CENTRALA dla kosztów spółkowych + dodaje nowe lokale z SQLite bazy
    lokale_to_use = memory.get_lokale_hybrid_test()
    logger.info(f"✅ HYBRID: Loaded {len(lokale_to_use)} lokali do edytora (JSON+SQLite)")
    
    # Render editor template
    # 🔧 SERENA FIX: Use SystemMemory for categories (db_service.get_kategorie() doesn't exist)
    kategorie_list = [cat['name'] if isinstance(cat, dict) else cat for cat in memory.get_kategorie()]
    
    logger.info(f"🔍 DEBUG: TYP_DOKUMENTU_OPTIONS = {TYP_DOKUMENTU_OPTIONS}")
    
    logger.info(f"🔍 TEMPLATE: Using editor_corrected_side.html")
    return render_template('editor_corrected_side.html',
                         kategorie=kategorie_list,
                         lokale=lokale_to_use,
                         typy_dokumentow=TYP_DOKUMENTU_OPTIONS,
                         supported_currencies=['PLN', 'USD', 'EUR', 'GBP', 'CHF'],
                         source=source,
                         item_id=item_id)

@editor_bp.route('/api/editor-data')
def get_editor_data():
    """
    Universal data API - returns standardized data regardless of source
    """
    source = request.args.get('source', 'upload')
    item_id = request.args.get('id', '')
    
    logger.info(f"📊 Loading editor data: source={source}, id={item_id}")
    
    try:
        if source == 'upload':
            return get_upload_data(item_id)
        elif source == 'dropzone':
            return get_dropzone_data(item_id)
        elif source == 'edit':
            return get_existing_data(item_id)
        else:
            return jsonify({'error': f'Unknown source: {source}'}), 400
            
    except Exception as e:
        logger.error(f"❌ Error loading editor data: {e}")
        return jsonify({'error': str(e)}), 500

def get_upload_data(session_id):
    """Load data from upload session"""
    session_key = f'upload_data_{session_id}'
    data = session.get(session_key, {})
    
    # 🔍 SERENA DEBUG: Log session data for debugging
    logger.info(f"🔍 EDITOR DEBUG: Loading session_id={session_id}, key={session_key}")
    logger.info(f"🔍 EDITOR DEBUG: Session data keys: {list(data.keys()) if data else 'NO DATA'}")
    if data:
        logger.info(f"🔍 EDITOR DEBUG: invoice_data keys: {list(data.get('invoice_data', {}).keys())}")
        logger.info(f"🔍 EDITOR DEBUG: preview_file: {data.get('preview_file')}")
    
    if not data:
        return jsonify({'error': 'Upload session not found or expired'}), 404
    
    return jsonify({
        'success': True,
        'data': data.get('invoice_data', {}),
        'preview_file': data.get('preview_file'),
        'source': 'upload',
        'is_paragon': data.get('is_paragon', False),  # 🆕 FIX: Include paragon detection result
        'document_type': data.get('document_type', 'invoice'),  # 🆕 FIX: Include document type
        'metadata': {
            'session_id': session_id,
            'original_filename': data.get('original_filename'),
            'processed_at': data.get('processed_at')
        }
    })

def get_dropzone_data(item_id):
    """Load data from dropzone processing - reads directly from temp files"""
    logger.info(f"🔍 Loading dropzone data for item_id: {item_id}")
    
    # Extract file_id from item_id (format: "dropzone_FILE_ID")
    if item_id.startswith('dropzone_'):
        file_id = item_id.replace('dropzone_', '')
    else:
        file_id = item_id
        
    logger.info(f"🔍 Extracted file_id: {file_id}")
    
    # Try to load data from temp file
    import os
    import json
    
    temp_data_file = f"/tmp/dropzone_data_{file_id}.json"
    logger.info(f"🔍 Looking for temp file: {temp_data_file}")
    
    if not os.path.exists(temp_data_file):
        logger.warning(f"⚠️ Temp data file not found: {temp_data_file}")
        logger.info(f"🔄 Attempting to recreate data from Google Drive for {file_id}")
        
        # 🧠 FALLBACK v1.46: Recreate data with Sequential Document Classifier
        try:
            from services.workflow_service import WorkflowService
            
            # Get file info from Google Drive using direct API
            workflow_service = WorkflowService()
            
            # Use Google Drive API directly
            from googleapiclient.discovery import build
            drive_service = workflow_service.drive_service
            
            file_info = drive_service.drive_service.files().get(
                fileId=file_id,
                fields="id,name,createdTime,modifiedTime",
                supportsAllDrives=True
            ).execute()
            
            if not file_info:
                raise Exception(f"File {file_id} not found in Google Drive")
            
            filename = file_info.get('name', f'unknown_{file_id}')
            logger.info(f"🔄 Processing {filename} with Sequential Document Classifier...")
            
            # Download file for processing
            temp_path = f"/tmp/dropzone_fallback_{file_id}"
            
            # Determine file extension from filename
            file_ext = os.path.splitext(filename)[1].lower()
            if file_ext:
                temp_path += file_ext
                
            success = workflow_service.drive_service.download_file(file_id, temp_path)
            if not success:
                raise Exception(f"Failed to download file {file_id}")
            
            # Extract text using OCR
            if file_ext in ['.jpg', '.jpeg', '.png', '.heic']:
                logger.info(f"🖼️ Processing image: {filename}")
                extracted_text = workflow_service.ocr_service.extract_text_from_pdf(temp_path)
            else:
                logger.info(f"📄 Processing document: {filename}")  
                extracted_text = workflow_service.ocr_service.extract_text_from_pdf(temp_path)
            
            if not extracted_text:
                raise Exception("OCR extraction failed - no text found")
            
            logger.info(f"✅ OCR extracted {len(extracted_text)} characters")
            
            # Run AI analysis with Sequential Document Classifier
            ocr_data = {
                'entities': {},
                'amounts': {},
                'text_length': len(extracted_text),
                'file_extension': file_ext,
                'filename': filename
            }
            
            ai_result = workflow_service.ai_service.analyze_invoice_text(extracted_text, ocr_data=ocr_data)
            
            if not ai_result:
                raise Exception("AI analysis failed")
                
            logger.info(f"✅ AI analysis completed for {filename}")
            
            # Save processing data to cache
            processing_data = {
                'file_id': file_id,
                'ai_data': ai_result,
                'extracted_text': extracted_text,
                'processed_at': datetime.now().isoformat(),
                'status': 'ready_for_edit',
                'fallback_processed': True  # Mark as fallback processing
            }
            
            # Save to cache file
            with open(temp_data_file, 'w', encoding='utf-8') as f:
                json.dump(processing_data, f, ensure_ascii=False, indent=2)
            
            # Create preview copy
            preview_path = f"/tmp/dropzone_{file_id}{file_ext}"
            if not os.path.exists(preview_path):
                import shutil
                shutil.copy2(temp_path, preview_path)
            
            # Clean up temp download
            os.remove(temp_path)
            
            # 🎯 DOCUMENT TYPE MAPPING: Keep AI detected types as they are
            ai_typ = ai_result.get('typ', 'Faktura')
            # No mapping needed - use detected type directly
            
            # Use AI result as editor data
            editor_data = ai_result
            
            # 🔧 SERENA FIX: Determine correct preview extension based on actual file 
            # Check what file actually exists instead of assuming .pdf (fallback section)
            preview_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.heic']
            preview_file = f"/tmp/dropzone_{file_id}{file_ext}"  # Use correct extension
            
            for ext in preview_extensions:
                candidate_path = f"/tmp/dropzone_{file_id}{ext}"
                if os.path.exists(candidate_path):
                    preview_file = candidate_path
                    logger.info(f"🔍 SERENA FALLBACK: Found preview file with extension {ext}: {candidate_path}")
                    break
            
            response_data = {
                'success': True,
                'data': editor_data,
                'preview_file': preview_file,
                'temp_file_path': preview_file,
                'source': 'dropzone',
                'is_paragon': editor_data.get('is_paragon', False),
                'document_type': editor_data.get('typ', 'Faktura'),
                'metadata': {
                    'item_id': item_id,
                    'file_id': file_id,
                    'auto_processed': True,  # Sequential Document Classifier processed
                    'fallback_processed': True,
                    'sequential_classification': editor_data.get('sequential_classification'),
                    'filename': filename,
                    'created_at': file_info.get('createdTime'),
                    'extracted_text_preview': extracted_text[:500] if extracted_text else 'No text available'
                }
            }
            
            logger.info(f"✅ Sequential fallback processing completed for {file_id}")
            return jsonify(response_data)
            
        except Exception as fallback_error:
            logger.error(f"❌ Sequential fallback failed: {fallback_error}")
            logger.exception("Full traceback:")
            return jsonify({
                'error': f'Dropzone data not found and Sequential processing failed for {file_id}',
                'error_details': str(fallback_error),
                'suggestion': 'File may need manual reprocessing or check Google Drive access'
            }), 404
    
    try:
        with open(temp_data_file, 'r', encoding='utf-8') as f:
            temp_data = json.load(f)
            logger.info(f"✅ Loaded temp data for {file_id}")
        
        # Extract AI data and convert to editor format
        ai_data = temp_data.get('ai_data', {})
        
        # Map AI fields to editor fields - ensure numeric fields are properly converted
        # 🔧 SERENA FIX: Use 'brutto' key to match HTML field ID
        
        # 🎯 DOCUMENT TYPE MAPPING: Map AI types to dropdown values
        ai_typ = ai_data.get('typ', 'Faktura')
        
        # Map AI types to available dropdown options
        type_mapping = {
            'Zaliczka': 'Faktura zaliczkowa',  # AI 'Zaliczka' → dropdown 'Faktura zaliczkowa'
            'Paragon': 'Paragon',
            'Faktura': 'Faktura',
            'Proforma': 'Proforma',
            'Korekta': 'Korekta'
        }
        
        mapped_typ = type_mapping.get(ai_typ, ai_typ)
            
        logger.info(f"🎯 MAPPING: AI typ '{ai_typ}' → dropdown '{mapped_typ}'")
            
        editor_data = {
            'kontrahent': ai_data.get('kontrahent', ''),
            'numer_faktury': ai_data.get('numer_faktury', ''),
            'nip': ai_data.get('nip', ''),
            'kwota_netto': float(ai_data.get('kwota_netto', 0.0) or 0.0),
            'vat': float(ai_data.get('vat', 0.0) or 0.0),
            'brutto': float(ai_data.get('brutto', ai_data.get('kwota_brutto', 0.0)) or 0.0),  # Changed key to 'brutto'
            'data_wystawienia': ai_data.get('data_wystawienia', ''),
            'termin_platnosci': ai_data.get('termin_platnosci', ''),
            'przedmiot': ai_data.get('przedmiot', ''),
            'numer_konta': ai_data.get('numer_konta', ''),
            'status_platnosci': _map_payment_status(ai_data.get('status_platnosci', 'Nieopłacona')),
            'kategoria': '',  # Will be suggested by frontend
            'lokal': '',  # Will be suggested by frontend
            'typ': mapped_typ,  # Add typ field for frontend detection
            'typ_dokumentu': mapped_typ,  # Use mapped document type
            'is_paragon': ai_data.get('is_paragon', False),  # Add is_paragon flag
            'typ_kosztu': 'Stały'  # Default
        }
        
        # 🔧 SERENA FIX: Determine correct preview extension based on actual file 
        # Check what file actually exists instead of assuming .pdf
        preview_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.heic']
        preview_file = f"/tmp/dropzone_{file_id}.pdf"  # Default fallback
        
        for ext in preview_extensions:
            candidate_path = f"/tmp/dropzone_{file_id}{ext}"
            if os.path.exists(candidate_path):
                preview_file = candidate_path
                logger.info(f"🔍 SERENA: Found preview file with extension {ext}: {candidate_path}")
                break
        
        response_data = {
            'success': True,
            'data': editor_data,
            'preview_file': preview_file,
            'temp_file_path': preview_file,
            'source': 'dropzone',
            'is_paragon': temp_data.get('ai_data', {}).get('is_paragon', False),  # 🚀 SERENA: Include paragon detection
            'document_type': 'paragon' if temp_data.get('ai_data', {}).get('is_paragon') else 'invoice',  # 🚀 SERENA: Document type
            'metadata': {
                'item_id': item_id,
                'file_id': file_id,
                'auto_processed': True,
                'processed_at': temp_data.get('processed_at'),
                'extracted_text_preview': temp_data.get('extracted_text', '')[:200] + '...' if temp_data.get('extracted_text') else ''
            }
        }
        
        logger.info(f"✅ Returning dropzone data with kontrahent: {editor_data.get('kontrahent')}")
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"❌ Error reading dropzone temp file: {e}")
        return jsonify({'error': f'Failed to load dropzone data: {str(e)}'}), 500

def get_existing_data(invoice_id):
    """Load data from existing invoice"""
    # TODO: Implement loading from database
    # For now, return mock data
    return jsonify({
        'success': True,
        'data': {
            'kontrahent': 'Existing Invoice Ltd',
            'numer_faktury': f'INV/{invoice_id}',
            'kwota_brutto': 2500.00,
            'status_platnosci': 'Opłacona'
        },
        'preview_file': f'invoice_{invoice_id}.pdf',
        'source': 'edit',
        'metadata': {
            'invoice_id': invoice_id,
            'last_modified': '2025-08-03T10:00:00Z'
        }
    })

@editor_bp.route('/api/editor-save', methods=['POST'])
def save_from_editor():
    """
    Universal save endpoint - handles saving regardless of source
    """
    try:
        data = request.get_json() if request.is_json else request.form.to_dict()
        source = data.get('source', 'upload')
        
        logger.info(f"💾 Saving from editor: source={source}")
        
        # TODO: Implement actual saving logic
        # For now, just return success
        
        return jsonify({
            'success': True,
            'message': 'Faktura została zapisana pomyślnie',
            'source': source,
            'saved_at': time.time()
        })
        
    except Exception as e:
        logger.error(f"❌ Error saving from editor: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/upload_and_process', methods=['POST'])
def upload_and_process():
    """
    Simplified upload endpoint that processes and redirects to editor
    """
    try:
        files = request.files.getlist('files')
        if not files or not files[0].filename:
            return jsonify({'error': 'No files provided'}), 400
        
        # Generate session ID
        session_id = f"upload_{int(time.time())}"
        
        # Mock processing - in real implementation this would:
        # 1. Save files to temp
        # 2. Run OCR + AI processing
        # 3. Create preview
        # 4. Store in session
        
        # For now, create mock data
        mock_data = {
            'invoice_data': {
                'kontrahent': 'Test Company',
                'numer_faktury': 'TEST/001/2025',
                'kwota_brutto': 1230.00,
                'status_platnosci': 'Nieopłacona',
                'data_wystawienia': '2025-08-03'
            },
            'preview_file': f'preview_{session_id}.pdf',
            'original_filename': files[0].filename,
            'processed_at': time.time()
        }
        
        # Store in session
        session[f'upload_data_{session_id}'] = mock_data
        
        logger.info(f"📄 Mock upload processed: {session_id}")
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'message': 'Files processed successfully'
        })
        
    except Exception as e:
        logger.error(f"❌ Upload processing error: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/check-dropzone', methods=['POST'])
def check_dropzone():
    """
    Manual trigger to check dropzone inbox for new files
    """
    try:
        from services.dropzone_manager import check_and_process_new_files
        
        logger.info("🔍 Manual dropzone check triggered")
        
        # Check and process new files
        processed_count = check_and_process_new_files()
        
        return jsonify({
            'success': True,
            'processed_count': processed_count,
            'message': f'Przetworzono {processed_count} nowych plików' if processed_count > 0 else 'Brak nowych plików w inbox'
        })
        
    except Exception as e:
        logger.error(f"❌ Error checking dropzone: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/dropzone-stats', methods=['GET'])
def get_dropzone_stats():
    """
    Get current statistics using V2 service-oriented system
    """
    try:
        from services.dropzone_manager_v2 import get_dropzone_manager_v2
        
        # Get V2 manager and comprehensive stats
        manager_v2 = get_dropzone_manager_v2()
        workflow_stats = manager_v2.get_workflow_stats()
        
        # Extract folder stats for backward compatibility
        folder_stats = workflow_stats.get('folder_stats', {})
        
        # Enhanced stats with V2 capabilities
        combined_stats = {
            # Drive folder counts (backward compatible)
            'inbox': folder_stats.get('inbox', 0),
            'processing': folder_stats.get('processing', 0),
            'errors': folder_stats.get('errors', 0),
            'processed': folder_stats.get('processed', 0),
            'target': folder_stats.get('target', 0),
            
            # V2 Enhanced info
            'queue_status': workflow_stats.get('queue_status', {}),
            'service_health': workflow_stats.get('service_health', {}),
            'cache_stats': workflow_stats.get('cache_stats', {}),
            
            # Folder breakdown for detailed info
            'folder_breakdown': folder_stats
        }
        
        return jsonify({
            'success': True,
            'stats': combined_stats,
            'version': 'V2',
            'enhanced_features': True
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting dropzone stats: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/finalize-dropzone-file', methods=['POST'])
def finalize_dropzone_file():
    """Move dropzone file to final destination with proper naming after save"""
    logger.info("🚀 FINALIZE DROPZONE: API endpoint called")
    try:
        data = request.get_json()
        file_id = data.get('file_id')
        lp_number = data.get('lp')
        kontrahent = data.get('kontrahent')
        kwota_brutto = data.get('brutto')
        
        logger.info(f"📋 FINALIZE DROPZONE: Received data:")
        logger.info(f"   file_id: {file_id}")
        logger.info(f"   lp: {lp_number}")
        logger.info(f"   kontrahent: {kontrahent}")
        logger.info(f"   brutto: {kwota_brutto}")
        
        if not file_id:
            logger.error("❌ FINALIZE DROPZONE: Missing file_id!")
            return jsonify({'error': 'Missing file_id'}), 400
        
        logger.info(f"🎯 FINALIZE DROPZONE: Starting finalization for file: {file_id}")
        
        from services.dropzone_manager import dropzone_manager
        logger.info("📦 FINALIZE DROPZONE: Dropzone manager imported")
        
        success, drive_link = dropzone_manager.move_to_final_destination(
            file_id, lp_number, kontrahent, kwota_brutto
        )
        
        logger.info(f"🔄 FINALIZE DROPZONE: Move result - success: {success}, drive_link: {drive_link}")
        
        if success:
            # Update database with drive_link
            logger.info("💾 FINALIZE DROPZONE: Updating database with drive_link...")
            try:
                from services.database_service import get_database_service
                db_service = get_database_service()
                
                # Find invoice by LP number and update drive_link
                with db_service.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute("UPDATE faktury SET drive_link = ? WHERE lp = ?", (drive_link, lp_number))
                    conn.commit()
                    
                if cursor.rowcount > 0:
                    logger.info(f"✅ FINALIZE DROPZONE: Updated drive_link in database for LP: {lp_number}")
                else:
                    logger.warning(f"⚠️ FINALIZE DROPZONE: No invoice found with LP: {lp_number} to update drive_link")
                    
            except Exception as db_error:
                logger.error(f"❌ FINALIZE DROPZONE: Failed to update drive_link in database: {db_error}")
            
            logger.info("✅ FINALIZE DROPZONE: Returning success response")
            return jsonify({
                'success': True,
                'message': f'File moved and renamed successfully',
                'drive_link': drive_link
            })
        else:
            logger.error(f"❌ FINALIZE DROPZONE: File move failed - {drive_link}")
            return jsonify({'error': f'Failed to move file: {drive_link}'}), 500
            
    except Exception as e:
        logger.error(f"❌ FINALIZE DROPZONE: Fatal error in endpoint: {e}")
        import traceback
        logger.error(f"🔍 FINALIZE DROPZONE: Full traceback: {traceback.format_exc()}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/check-dropzone-simple', methods=['POST'])
def check_dropzone_simple():
    """
    V2 dropzone processing - check and process new files
    """
    try:
        from services.dropzone_manager_v2 import get_dropzone_manager_v2
        
        logger.info("🚀 V2: Dropzone processing triggered")
        
        # Use V2 manager to check and process files
        manager_v2 = get_dropzone_manager_v2()
        result = manager_v2.check_and_process_new_files(skip_move=False)
        
        # V2 returns more detailed information
        processed_count = result.get('processed_count', 0)
        failed_count = result.get('failed_count', 0)
        
        success_msg = f'✅ V2: Przetworzono {processed_count} nowych plików'
        if failed_count > 0:
            success_msg += f', {failed_count} niepowodzeń'
        if processed_count == 0:
            success_msg = '📭 V2: Brak nowych plików w inbox'
        
        return jsonify({
            'success': result.get('success', True),
            'processed_count': processed_count,
            'failed_count': failed_count,
            'failed_files': result.get('failed_files', []),
            'cleaned_files': result.get('cleaned_files', 0),
            'stats': result.get('stats', {}),
            'message': success_msg,
            'version': 'V2'
        })
        
    except Exception as e:
        logger.error(f"❌ V2: Error in dropzone processing: {e}")
        return jsonify({'error': str(e), 'version': 'V2'}), 500

@editor_bp.route('/api/test-drive-permissions', methods=['POST'])
def test_drive_permissions():
    """
    Test Google Drive permissions for folder operations
    """
    try:
        from services.dropzone_manager import dropzone_manager
        from config.settings import (
            WORKFLOW_INBOX_FOLDER_ID, WORKFLOW_PROCESSING_FOLDER_ID,
            WORKFLOW_PROCESSED_FOLDER_ID, WORKFLOW_ERRORS_FOLDER_ID
        )
        
        logger.info("🧪 Testing Google Drive folder permissions...")
        
        # Test 1: Get inbox files
        inbox_files = dropzone_manager.check_inbox_for_new_files(hours_back=24)
        
        if not inbox_files:
            return jsonify({
                'success': False,
                'error': 'No files in inbox to test with'
            })
        
        test_file = inbox_files[0]
        file_id = test_file['id']
        filename = test_file['name']
        
        logger.info(f"🎯 Testing with file: {filename} (ID: {file_id})")
        
        # Test 2: Get file metadata
        try:
            file_metadata = dropzone_manager.drive_service.files().get(
                fileId=file_id,
                fields='parents,name,driveId,permissions,capabilities',
                supportsAllDrives=True
            ).execute()
            
            result = {
                'success': True,
                'test_file': {
                    'name': filename,
                    'id': file_id,
                    'parents': file_metadata.get('parents', []),
                    'driveId': file_metadata.get('driveId'),
                    'permissions_count': len(file_metadata.get('permissions', [])),
                    'capabilities': file_metadata.get('capabilities', {}),
                    'can_edit': file_metadata.get('capabilities', {}).get('canEdit', False),
                    'can_move_item_into_team_drive': file_metadata.get('capabilities', {}).get('canMoveItemIntoTeamDrive', False)
                },
                'folder_ids': {
                    'inbox': WORKFLOW_INBOX_FOLDER_ID,
                    'processing': WORKFLOW_PROCESSING_FOLDER_ID, 
                    'processed': WORKFLOW_PROCESSED_FOLDER_ID,
                    'errors': WORKFLOW_ERRORS_FOLDER_ID
                }
            }
            
            # Test 3: Try ACTUAL move operation
            logger.info("🔄 Testing REAL move operation...")
            
            try:
                current_parents = file_metadata.get('parents', [])
                
                # Try the actual move operation
                logger.info(f"🚚 Attempting to move {filename} from {current_parents} to {WORKFLOW_PROCESSING_FOLDER_ID}")
                
                dropzone_manager.drive_service.files().update(
                    fileId=file_id,
                    addParents=WORKFLOW_PROCESSING_FOLDER_ID,
                    removeParents=','.join(current_parents),
                    supportsAllDrives=True
                ).execute()
                
                logger.info(f"✅ Successfully moved {filename} to processing folder")
                
                result['move_test'] = {
                    'status': 'success',
                    'message': f'File moved from {current_parents} to processing folder',
                    'current_parents': current_parents,
                    'target_folder': WORKFLOW_PROCESSING_FOLDER_ID
                }
                
            except Exception as move_error:
                logger.error(f"❌ Move failed: {move_error}")
                logger.error(f"❌ Move error type: {type(move_error).__name__}")
                
                # Try using our dropzone_manager move function (with fallback)
                logger.info("🔄 Trying dropzone_manager.move_file_to_folder with fallback...")
                try:
                    fallback_success = dropzone_manager.move_file_to_folder(file_id, WORKFLOW_PROCESSING_FOLDER_ID)
                    if fallback_success:
                        result['move_test'] = {
                            'status': 'success_via_fallback',
                            'message': 'Move succeeded using copy + delete fallback',
                            'original_error': str(move_error),
                            'current_parents': current_parents,
                            'target_folder': WORKFLOW_PROCESSING_FOLDER_ID
                        }
                    else:
                        result['move_test'] = {
                            'status': 'fallback_failed',
                            'error': 'Both direct move and fallback failed',
                            'original_error': str(move_error),
                            'error_type': type(move_error).__name__
                        }
                except Exception as fallback_error:
                    result['move_test'] = {
                        'status': 'fallback_exception',
                        'error': str(fallback_error),
                        'fallback_error_type': type(fallback_error).__name__,
                        'original_error': str(move_error),
                        'error_type': type(move_error).__name__
                    }
            
            return jsonify(result)
            
        except Exception as metadata_error:
            return jsonify({
                'success': False,
                'error': f'Failed to get file metadata: {metadata_error}'
            })
        
    except Exception as e:
        logger.error(f"❌ Error testing Drive permissions: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/dropzone-processing-files', methods=['GET'])
def get_processing_files():
    """Get list of files in processing folder with pagination - V2 Implementation"""
    try:
        from services.dropzone_manager_v2 import get_dropzone_manager_v2
        
        # Get pagination parameters
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 10))
        
        # Validate pagination parameters
        if page < 1:
            page = 1
        if limit < 1 or limit > 50:  # Max 50 per page for safety
            limit = 10
            
        logger.info(f"📋 V2: Getting processing files (page {page}, limit {limit})...")
        
        # Use V2 dropzone manager
        manager_v2 = get_dropzone_manager_v2()
        result = manager_v2.get_processing_files(page=page, limit=limit)
        
        logger.info(f"📊 V2: Returning processing files result: {len(result.get('files', []))} files")
        
        return jsonify({
            'success': result.get('success', True),
            'files': result.get('files', []),
            'pagination': result.get('pagination', {}),
            'version': 'V2'
        })
        
    except Exception as e:
        logger.error(f"❌ V2: Error getting processing files: {e}")
        return jsonify({'error': str(e), 'version': 'V2'}), 500

@editor_bp.route('/api/dropzone-state-repair', methods=['POST'])
def repair_dropzone_states():
    """Repair corrupted or inconsistent file states"""
    try:
        from services.dropzone_manager import dropzone_manager
        
        # Get dry_run parameter (default True for safety)
        data = request.get_json() or {}
        dry_run = data.get('dry_run', True)
        
        logger.info(f"🔧 State repair requested (dry_run={dry_run})...")
        
        # Run repair
        repair_result = dropzone_manager.repair_file_states(dry_run=dry_run)
        
        return jsonify({
            'success': True,
            'repair_result': repair_result
        })
        
    except Exception as e:
        logger.error(f"❌ Error repairing states: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/dropzone-file-history/<file_id>', methods=['GET'])
def get_file_state_history(file_id):
    """Get state history for a specific file"""
    try:
        from services.dropzone_manager import dropzone_manager
        
        # Get file with history
        files = dropzone_manager.get_files_by_state(state=None, include_history=True)
        target_file = next((f for f in files if f['file_id'] == file_id), None)
        
        if not target_file:
            return jsonify({'error': 'File not found'}), 404
        
        return jsonify({
            'success': True,
            'file_id': file_id,
            'filename': target_file['filename'],
            'current_state': target_file['state'],
            'state_display': target_file['state_display'],
            'state_history': target_file.get('state_history', [])
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting file history: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/dropzone-states', methods=['GET'])
def get_available_states():
    """Get list of available states and their display names"""
    try:
        from services.dropzone_manager import FileState
        
        states = []
        for state in FileState:
            states.append({
                'value': state.value,
                'display': FileState.get_display_name(state.value),
                'valid_transitions': FileState.get_valid_transitions(state.value)
            })
        
        return jsonify({
            'success': True,
            'states': states
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting states: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/advance-payment-check', methods=['POST'])
def check_advance_payment():
    """
    🚀 SERENA: Check for advance payment matches for current invoice
    """
    try:
        data = request.get_json()
        invoice_data = data.get('invoice_data', {})
        
        logger.info("🔍 ADVANCE: Checking for potential advance payment matches")
        
        from services.advance_payment_service import AdvancePaymentService
        advance_service = AdvancePaymentService()
        
        # Find potential matches
        potential_matches = advance_service.find_potential_advance_matches(invoice_data)
        
        if potential_matches:
            from services.advance_payment_service import create_advance_matching_ui_data
            ui_data = create_advance_matching_ui_data(potential_matches)
            
            return jsonify({
                'success': True,
                'has_matches': True,
                'matches_count': len(potential_matches),
                'ui_data': ui_data,
                'message': f'Znaleziono {len(potential_matches)} potencjalnych zaliczek do rozliczenia'
            })
        else:
            return jsonify({
                'success': True,
                'has_matches': False,
                'message': 'Nie znaleziono zaliczek do rozliczenia'
            })
            
    except Exception as e:
        logger.error(f"❌ ADVANCE: Error checking advance payments: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/advance-payment-apply', methods=['POST'])
def apply_advance_payment():
    """
    🚀 SERENA: Apply advance payment offset to current invoice
    """
    try:
        data = request.get_json()
        invoice_data = data.get('invoice_data', {})
        advance_lp = data.get('advance_lp')
        
        if not advance_lp:
            return jsonify({'error': 'Missing advance_lp parameter'}), 400
        
        logger.info(f"💰 ADVANCE: Applying offset for advance LP {advance_lp}")
        
        from services.advance_payment_service import AdvancePaymentService
        advance_service = AdvancePaymentService()
        
        # Apply advance offset
        modified_data = advance_service.apply_advance_offset(invoice_data, advance_lp)
        
        return jsonify({
            'success': True,
            'modified_data': modified_data,
            'message': f'Zaliczka LP {advance_lp} została rozliczona'
        })
        
    except Exception as e:
        logger.error(f"❌ ADVANCE: Error applying advance payment: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/advance-payment-stats', methods=['GET'])
def get_advance_payment_stats():
    """
    🚀 SERENA: Get advance payment system statistics
    """
    try:
        from services.advance_payment_service import AdvancePaymentService
        advance_service = AdvancePaymentService()
        
        stats = advance_service.get_advance_summary_stats()
        
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"❌ ADVANCE: Error getting stats: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/advance-payment-scan-retrospective', methods=['POST'])
def scan_retrospective_advances():
    """
    🔍 SERENA: Scan existing invoices for advance payment keywords
    Solves chronology problem - finds existing invoices that mention advances
    """
    try:
        from services.advance_payment_service import AdvancePaymentService
        advance_service = AdvancePaymentService()
        
        # Scan existing invoices
        potential_invoices = advance_service.scan_existing_invoices_for_advance_keywords()
        
        return jsonify({
            'success': True,
            'found_count': len(potential_invoices),
            'potential_invoices': potential_invoices,
            'message': f'Znaleziono {len(potential_invoices)} faktur z wzmiankami o zaliczkach'
        })
        
    except Exception as e:
        logger.error(f"❌ ADVANCE: Error in retrospective scan: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/advance-payment-link-retroactive', methods=['POST'])
def link_retroactive_advance():
    """
    🔗 SERENA: Create retroactive link between existing invoice and advance
    """
    try:
        data = request.get_json()
        invoice_lp = data.get('invoice_lp')
        advance_lp = data.get('advance_lp') 
        user_notes = data.get('notes', '')
        
        if not invoice_lp or not advance_lp:
            return jsonify({'error': 'Missing invoice_lp or advance_lp'}), 400
        
        from services.advance_payment_service import AdvancePaymentService
        advance_service = AdvancePaymentService()
        
        # Create retroactive link
        success = advance_service.create_retroactive_advance_link(
            invoice_lp, advance_lp, user_notes
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Powiązano fakturę LP {invoice_lp} z zaliczką LP {advance_lp}'
            })
        else:
            return jsonify({'error': 'Failed to create retroactive link'}), 500
            
    except Exception as e:
        logger.error(f"❌ ADVANCE: Error creating retroactive link: {e}")
        return jsonify({'error': str(e)}), 500

def _map_payment_status(ai_status: str) -> str:
    """Map AI payment status to dropdown values"""
    status_mapping = {
        'oplacony': 'Opłacona',
        'nieoplacony': 'Nieopłacona', 
        'czesciowo_oplacony': 'Częściowo opłacona',
        'anulowany': 'Anulowana'
    }
    
    return status_mapping.get(ai_status.lower(), ai_status)

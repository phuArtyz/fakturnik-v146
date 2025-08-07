#!/usr/bin/env python3
# 🎯 UNIFIED EDITOR BLUEPRINT - Universal editor for all sources
# Handles: upload, dropzone, edit existing

import os
import json
import time
import logging
from flask import Blueprint, request, render_template, jsonify, session, redirect, url_for

# Configuration
from config.settings import UPLOAD_FOLDER, LOKALE, KATEGORIE, TYP_DOKUMENTU_OPTIONS

# Services
from services.system_memory import get_system_memory

# Create blueprint
editor_bp = Blueprint('editor', __name__)

logger = logging.getLogger(__name__)

@editor_bp.route('/editor')
def unified_editor():
    """
    Universal editor - handles all sources
    Usage:
    - /editor?source=upload&id=xyz     (after upload)
    - /editor?source=dropzone&id=xyz   (from folder watcher)
    - /editor?source=edit&id=123       (edit existing)
    """
    # Get source and ID from query params
    source = request.args.get('source', 'upload')
    item_id = request.args.get('id', '')
    
    logger.info(f"🎯 Unified Editor: source={source}, id={item_id}")
    
    # Load system data
    memory = get_system_memory()
    
    # Render editor template
    return render_template('editor.html',
                         kategorie=memory.get_kategorie(),
                         lokale=memory.get_lokale(),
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
    
    if not data:
        return jsonify({'error': 'Upload session not found or expired'}), 404
    
    return jsonify({
        'success': True,
        'data': data.get('invoice_data', {}),
        'preview_file': data.get('preview_file'),
        'source': 'upload',
        'metadata': {
            'session_id': session_id,
            'original_filename': data.get('original_filename'),
            'processed_at': data.get('processed_at')
        }
    })

def get_dropzone_data(item_id):
    """Load data from dropzone processing"""
    # Check if we have stored dropzone data for this item
    dropzone_key = f'dropzone_data_{item_id}'
    data = session.get(dropzone_key, {})
    
    if not data:
        return jsonify({'error': 'Dropzone session not found or expired'}), 404
    
    return jsonify({
        'success': True,
        'data': data.get('invoice_data', {}),
        'preview_file': data.get('preview_file'),
        'source': 'dropzone',
        'metadata': {
            'item_id': item_id,
            'auto_processed': True,
            'original_filename': data.get('original_filename'),
            'processed_at': data.get('processed_at'),
            'file_id': data.get('file_id')
        }
    })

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
        result = check_and_process_new_files()
        
        # Store successful dropzone data in session for editor access
        if result.get('success') and result.get('files'):
            for file_result in result['files']:
                if file_result.get('success') and file_result.get('invoice_data'):
                    # Generate session ID for editor
                    session_id = f"dropzone_{int(time.time())}_{file_result['file_id'][:8]}"
                    
                    # Store in session
                    session[f'dropzone_data_{session_id}'] = {
                        'invoice_data': file_result['invoice_data'],
                        'preview_file': f"/tmp/dropzone_{file_result['file_id']}.pdf",
                        'original_filename': file_result['filename'],
                        'processed_at': time.time(),
                        'file_id': file_result['file_id']
                    }
                    
                    # Add editor URL to result
                    file_result['editor_url'] = f"/editor?source=dropzone&id={session_id}"
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"❌ Error checking dropzone: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/dropzone-stats', methods=['GET'])
def get_dropzone_stats():
    """
    Get current statistics for all dropzone folders
    """
    try:
        from services.dropzone_manager import get_dropzone_stats
        
        stats = get_dropzone_stats()
        
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting dropzone stats: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/finalize-dropzone-file', methods=['POST'])
def finalize_dropzone_file():
    """Move dropzone file to final destination with proper naming after save"""
    try:
        data = request.get_json()
        file_id = data.get('file_id')
        lp_number = data.get('lp')
        kontrahent = data.get('kontrahent')
        kwota_brutto = data.get('brutto')
        
        if not file_id:
            return jsonify({'error': 'Missing file_id'}), 400
        
        logger.info(f"🎯 Finalizing dropzone file: {file_id}")
        
        from services.dropzone_manager import dropzone_manager
        
        success = dropzone_manager.move_to_final_destination(
            file_id, lp_number, kontrahent, kwota_brutto
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': f'File moved and renamed successfully'
            })
        else:
            return jsonify({'error': 'Failed to move file'}), 500
            
    except Exception as e:
        logger.error(f"❌ Error finalizing dropzone file: {e}")
        return jsonify({'error': str(e)}), 500

@editor_bp.route('/api/check-dropzone-simple', methods=['POST'])
def check_dropzone_simple():
    """
    Simple dropzone test - process files without moving them
    """
    try:
        from services.dropzone_manager import check_and_process_new_files
        
        logger.info("🧪 Simple dropzone test triggered (no file moving)")
        
        # Check and process files without moving them
        result = check_and_process_new_files(skip_move=True)
        
        # Store successful dropzone data in session for editor access
        if result.get('success') and result.get('files'):
            for file_result in result['files']:
                if file_result.get('success') and file_result.get('invoice_data'):
                    # Generate session ID for editor
                    session_id = f"dropzone_{int(time.time())}_{file_result['file_id'][:8]}"
                    
                    # Store in session
                    session[f'dropzone_data_{session_id}'] = {
                        'invoice_data': file_result['invoice_data'],
                        'preview_file': f"/tmp/dropzone_{file_result['file_id']}.pdf",
                        'original_filename': file_result['filename'],
                        'processed_at': time.time(),
                        'file_id': file_result['file_id']
                    }
                    
                    # Add editor URL to result
                    file_result['editor_url'] = f"/editor?source=dropzone&id={session_id}"
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"❌ Error in simple dropzone test: {e}")
        return jsonify({'error': str(e)}), 500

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
    """Get list of files currently in processing folder waiting for editing"""
    try:
        from services.dropzone_manager import dropzone_manager
        from config.settings import WORKFLOW_PROCESSING_FOLDER_ID
        
        logger.info("📋 Getting list of files in processing folder...")
        
        # Get files from processing folder
        result = dropzone_manager.drive_service.files().list(
            q=f"'{WORKFLOW_PROCESSING_FOLDER_ID}' in parents",
            fields="files(id,name,createdTime,modifiedTime)",
            orderBy="modifiedTime desc",
            supportsAllDrives=True,
            includeItemsFromAllDrives=True
        ).execute()
        
        files = result.get('files', [])
        
        # Format files for display
        processing_files = []
        for file in files:
            file_id = file['id']
            filename = file['name']
            
            # Check if we have session data for this file
            # Try to find matching session by file_id
            session_key = None
            for key in session.keys():
                if key.startswith('dropzone_data_') and session.get(key, {}).get('file_id') == file_id:
                    session_key = key
                    break
            
            if session_key:
                # We have data for this file
                session_id = session_key.replace('dropzone_data_', '')
                invoice_data = session[session_key].get('invoice_data', {})
                processing_files.append({
                    'file_id': file_id,
                    'filename': filename,
                    'kontrahent': invoice_data.get('kontrahent', 'Brak danych'),
                    'kwota_brutto': invoice_data.get('kwota_brutto', 0),
                    'status': 'ready',
                    'editor_url': f'/editor?source=dropzone&id={session_id}',
                    'created_time': file.get('createdTime'),
                    'modified_time': file.get('modifiedTime')
                })
            else:
                # No session data yet
                processing_files.append({
                    'file_id': file_id,
                    'filename': filename,
                    'kontrahent': 'Oczekuje na przetworzenie',
                    'kwota_brutto': 0,
                    'status': 'pending',
                    'editor_url': None,
                    'created_time': file.get('createdTime'),
                    'modified_time': file.get('modifiedTime')
                })
        
        return jsonify({
            'success': True,
            'files': processing_files,
            'count': len(processing_files)
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting processing files: {e}")
        return jsonify({'error': str(e)}), 500
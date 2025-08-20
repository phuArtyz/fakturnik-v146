#!/usr/bin/env python3
# 🔄 SIMPLIFIED DROPZONE MANAGER - Performance Optimized
# Reduced from 1071 lines to ~250 lines - focusing on core functionality only

import os
import time
import logging
import tempfile
import json
import shutil
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaFileUpload
import io

# Configuration
from config.settings import (
    GOOGLE_CREDENTIALS_PATH, GOOGLE_DRIVE_SCOPES,
    WORKFLOW_INBOX_FOLDER_ID, WORKFLOW_PROCESSING_FOLDER_ID,
    WORKFLOW_PROCESSED_FOLDER_ID, WORKFLOW_TARGET_FOLDER_ID, 
    WORKFLOW_ERRORS_FOLDER_ID, UPLOAD_FOLDER
)

# Import file type detection function
from .workflow_service import detect_actual_file_type

logger = logging.getLogger(__name__)

class SimpleDropzoneManager:
    """Simplified dropzone manager - core functionality only"""
    
    def __init__(self):
        self.drive_service = self._init_drive_service()
        self.cache_file = "/tmp/dropzone_cache.json"
        self.max_queue_size = 7  # Limit concurrent processing
        
        # Folder IDs for easy access
        self.inbox_folder_id = WORKFLOW_INBOX_FOLDER_ID
        self.processing_folder_id = WORKFLOW_PROCESSING_FOLDER_ID
        self.processed_folder_id = WORKFLOW_PROCESSED_FOLDER_ID
        self.target_folder_id = WORKFLOW_TARGET_FOLDER_ID
        self.errors_folder_id = WORKFLOW_ERRORS_FOLDER_ID
        
    def _init_drive_service(self):
        """Initialize Google Drive service"""
        try:
            credentials = Credentials.from_service_account_file(
                GOOGLE_CREDENTIALS_PATH, 
                scopes=GOOGLE_DRIVE_SCOPES
            )
            return build('drive', 'v3', credentials=credentials)
        except Exception as e:
            logger.error(f"Failed to initialize Drive service: {e}")
            return None
    
    def get_folder_stats(self) -> Dict[str, int]:
        """Get counts for all workflow folders - CACHED"""
        cache = self._load_cache()
        last_update = cache.get('stats_updated', 0)
        
        # Cache for 2 minutes
        if time.time() - last_update < 120:
            return cache.get('folder_stats', {})
            
        stats = {}
        folders = {
            'inbox': WORKFLOW_INBOX_FOLDER_ID,
            'processing': WORKFLOW_PROCESSING_FOLDER_ID,
            'processed': WORKFLOW_PROCESSED_FOLDER_ID,
            'target': WORKFLOW_TARGET_FOLDER_ID,
            'errors': WORKFLOW_ERRORS_FOLDER_ID
        }
        
        for name, folder_id in folders.items():
            try:
                results = self.drive_service.files().list(
                    q=f"'{folder_id}' in parents and trashed=false",
                    fields="files(id)",
                    supportsAllDrives=True,
                    includeItemsFromAllDrives=True
                ).execute()
                stats[name] = len(results.get('files', []))
            except Exception as e:
                logger.error(f"Error counting {name} folder: {e}")
                stats[name] = 0
        
        # Update cache
        cache['folder_stats'] = stats
        cache['stats_updated'] = time.time()
        self._save_cache(cache)
        
        return stats
    
    def get_processing_files(self, page: int = 1, limit: int = 10) -> Dict:
        """Get paginated list of files in processing folder"""
        try:
            # Calculate offset
            offset = (page - 1) * limit
            
            # Get all files first (for total count)
            all_files = self.drive_service.files().list(
                q=f"'{WORKFLOW_PROCESSING_FOLDER_ID}' in parents and trashed=false",
                fields="files(id,name,createdTime,modifiedTime)",
                orderBy="createdTime desc",
                supportsAllDrives=True,
                includeItemsFromAllDrives=True
            ).execute().get('files', [])
            
            total = len(all_files)
            
            # Get paginated subset
            files = all_files[offset:offset + limit]
            
            # Process files with status
            processed_files = []
            for file in files:
                # Try to load processing data
                processing_file = f"/tmp/dropzone_data_{file['id']}.json"
                ai_data = {}
                multipage_data = {}
                if os.path.exists(processing_file):
                    try:
                        with open(processing_file, 'r', encoding='utf-8') as f:
                            processing_data = json.load(f)
                            ai_data = processing_data.get('parsed_data', processing_data.get('ai_data', {}))
                            # 🔍 SERENA: Load multipage information
                            multipage_data = {
                                'is_multipage': processing_data.get('is_multipage', False),
                                'total_pages': processing_data.get('total_pages', 1),
                                'multipage_info': processing_data.get('multipage_info', {})
                            }
                    except:
                        pass
                
                # 🆕 SERENA: Extract invoice number and check for duplicates
                # Debug: Check all possible keys for invoice number
                available_keys = list(ai_data.keys()) if ai_data else []
                numer_faktury = (
                    ai_data.get('numer_faktury') or 
                    ai_data.get('invoice_number') or 
                    ai_data.get('number') or 
                    ai_data.get('faktura_numer') or 
                    'Brak'
                )
                
                logger.info(f"🔍 SERENA DEBUG: File {file['id'][:8]}... AI keys: {available_keys}")
                logger.info(f"🔍 SERENA DEBUG: Invoice number found: '{numer_faktury}'")
                
                # Initialize duplicate detection variables
                is_duplicate_number = False
                duplicate_confidence = 0.0
                has_any_duplicates = False
                
                if numer_faktury != 'Brak':
                    try:
                        is_duplicate_number = self._check_invoice_number_duplicate(numer_faktury)
                    except Exception as dup_error:
                        logger.warning(f"⚠️ Error checking duplicate for {numer_faktury}: {dup_error}")
                        is_duplicate_number = False
                
                # 🔧 SERENA CRITICAL FIX: Also check for fuzzy duplicates to set proper confidence
                try:
                    from services.duplicate_detection_service import get_duplicate_detection_service
                    duplicate_service = get_duplicate_detection_service()
                    
                    # Quick duplicate check for confidence scoring
                    duplicate_result = duplicate_service.check_duplicates_unified(
                        invoice_data=ai_data,
                        source='dropzone',
                        check_proforma=False  # Skip proforma for performance
                    )
                    
                    if duplicate_result.get('has_duplicates'):
                        has_any_duplicates = True
                        duplicate_confidence = duplicate_result.get('confidence_score', 0.0)
                        logger.info(f"🎯 FUZZY DUPLICATES found for {numer_faktury}: confidence={duplicate_confidence:.2%}")
                    else:
                        duplicate_confidence = 1.0 if is_duplicate_number else 0.0
                        has_any_duplicates = is_duplicate_number
                        
                except Exception as fuzzy_error:
                    logger.warning(f"⚠️ Error checking fuzzy duplicates: {fuzzy_error}")
                    # Fallback to exact number check only
                    duplicate_confidence = 1.0 if is_duplicate_number else 0.0
                    has_any_duplicates = is_duplicate_number
                
                # 🔧 SERENA FIX: Determine correct preview extension based on original file
                original_filename = file['name']
                file_extension = os.path.splitext(original_filename)[1].lower() or '.pdf'
                preview_extension = file_extension if file_extension in ['.jpg', '.jpeg', '.png'] else '.pdf'
                
                file_info = {
                    'id': file['id'],
                    'file_id': file['id'],  # Add file_id for consistency
                    'name': file['name'],
                    'filename': file['name'],  # Frontend expects 'filename'
                    'created': file['createdTime'],
                    'modified': file['modifiedTime'],
                    'status': self._get_file_status(file['id']),
                    'status_display': '⏳ Oczekuje na edycję',
                    'preview_path': f"/tmp/dropzone_{file['id']}{preview_extension}",
                    # AI data or defaults
                    'kontrahent': ai_data.get('kontrahent', 'Nieznany'),
                    'kwota_brutto': ai_data.get('brutto', 0.00),
                    'numer_faktury': numer_faktury,  # 🆕 SERENA: Invoice number
                    'ai_data': ai_data,  # Include full AI data
                    'is_duplicate_number': is_duplicate_number,  # 🆕 SERENA: Exact duplicate flag
                    'has_duplicates': has_any_duplicates,  # 🔧 SERENA CRITICAL FIX: Include both exact AND fuzzy duplicates
                    'duplicate_confidence': duplicate_confidence,  # 🔧 SERENA: Real confidence score from detection service
                    # 🔍 SERENA: Add multipage information
                    'is_multipage': multipage_data.get('is_multipage', False),
                    'total_pages': multipage_data.get('total_pages', 1),
                    'multipage_info': multipage_data.get('multipage_info', {}),
                    'can_edit': True,
                    'needs_processing': not os.path.exists(processing_file),
                    'editor_url': f"/editor?source=dropzone&id=dropzone_{file['id']}"
                }
                processed_files.append(file_info)
            
            # 🔍 SERENA: Check for sub-documents (separate invoices from multipage files)
            processed_files.extend(self._get_sub_documents())
            
            return {
                'success': True,
                'files': processed_files,
                'pagination': {
                    'current_page': page,
                    'limit': limit,
                    'total_files': total,
                    'total_pages': (total + limit - 1) // limit,
                    'has_next': offset + limit < total,
                    'has_previous': page > 1,
                    'start_index': offset + 1 if total > 0 else 0,
                    'end_index': min(offset + limit, total)
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting processing files: {e}")
            return {
                'success': False,
                'files': [], 
                'pagination': {
                    'current_page': 1, 
                    'limit': limit, 
                    'total_files': 0, 
                    'total_pages': 0,
                    'has_next': False,
                    'has_previous': False,
                    'start_index': 0,
                    'end_index': 0
                }
            }
    
    def _get_file_status(self, file_id: str) -> str:
        """Get current status of file by checking OCR/AI data and location"""
        # Najpierw sprawdź czy mamy dane OCR/AI dla tego pliku
        processing_file = f"/tmp/dropzone_data_{file_id}.json"
        if os.path.exists(processing_file):
            try:
                with open(processing_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    status = data.get('status', 'unknown')
                    if status == 'ready_for_edit':
                        return "⏳ Oczekuje na edycję"
            except:
                pass
        
        # Fallback: sprawdź lokalizację pliku w Google Drive
        folders_to_check = [
            (WORKFLOW_PROCESSING_FOLDER_ID, "⏳ Oczekuje na edycję"),
            (WORKFLOW_TARGET_FOLDER_ID, "✅ Zakończone"),
            (WORKFLOW_ERRORS_FOLDER_ID, "❌ Błąd"),
            (WORKFLOW_PROCESSED_FOLDER_ID, "✅ Zakończone")
        ]
        
        for folder_id, status in folders_to_check:
            try:
                # Poprawne query - sprawdź czy plik istnieje w tym folderze
                results = self.drive_service.files().list(
                    q=f"'{folder_id}' in parents and trashed=false",
                    fields="files(id)",
                    supportsAllDrives=True,
                    includeItemsFromAllDrives=True
                ).execute()
                
                # Sprawdź czy file_id jest w wynikach
                found_files = results.get('files', [])
                if any(f['id'] == file_id for f in found_files):
                    return status
            except:
                continue
                
        return "🔍 Nie znaleziono"
    
    def check_inbox_for_new_files(self) -> List[str]:
        """Check inbox for new files to process - QUEUE LIMITED"""
        try:
            # Check current queue size
            current_queue = self._get_current_queue_size()
            if current_queue >= self.max_queue_size:
                logger.info(f"Queue full ({current_queue}/{self.max_queue_size}), skipping new files")
                return []
            
            results = self.drive_service.files().list(
                q=f"'{WORKFLOW_INBOX_FOLDER_ID}' in parents and trashed=false",
                fields="files(id,name)",
                pageSize=min(5, self.max_queue_size - current_queue),  # Limit batch size
                supportsAllDrives=True,
                includeItemsFromAllDrives=True
            ).execute()
            
            files = results.get('files', [])
            return [f['id'] for f in files]
            
        except Exception as e:
            logger.error(f"Error checking inbox: {e}")
            return []
    
    def process_file(self, file_id: str) -> bool:
        """🔍 SERENA: Process single file with multipage support for separate invoices"""
        try:
            # Download file
            temp_path = self._download_file(file_id)
            if not temp_path:
                return False
            
            # 🔧 v1.46.10: Convert HEIC to JPG for better browser compatibility
            try:
                from .image_converter import get_web_compatible_path
                success, web_path, message = get_web_compatible_path(temp_path, convert_if_needed=True)
                if success and web_path != temp_path:
                    logger.info(f"📸 HEIC converted: {temp_path} → {web_path}")
                    temp_path = web_path  # Use converted file for processing
                else:
                    logger.debug(f"📄 No conversion needed: {message}")
            except Exception as conv_error:
                logger.warning(f"⚠️ HEIC conversion failed (continuing with original): {conv_error}")
            
            # 🔍 SERENA: First check for multipage documents to handle separate invoices
            multipage_info = self._check_multipage(temp_path)
            
            if multipage_info and len(multipage_info.get('contexts', [])) > 1:
                # Multiple invoice groups detected - process each separately
                return self._process_multipage_document(file_id, temp_path, multipage_info)
            else:
                # Single invoice - use original processing
                return self._process_single_invoice(file_id, temp_path, multipage_info)
                
        except Exception as e:
            logger.error(f"❌ Error processing file {file_id}: {e}")
            self._move_to_errors(file_id, f"Processing error: {str(e)}")
            return False
    
    def _process_single_invoice(self, file_id: str, temp_path: str, multipage_info: Optional[Dict]) -> bool:
        """Process single invoice (original logic)"""
        try:
            # Extract text (OCR)
            text = self._extract_text(temp_path)
            if not text:
                self._move_to_errors(file_id, "OCR failed")
                return False
            
            if multipage_info and multipage_info.get('total_pages', 1) > 1:
                logger.info(f"🔍 MULTIPAGE: Single invoice with {multipage_info['total_pages']} pages in {file_id[:8]}...")
            
            # AI Analysis
            ai_data = self._analyze_with_ai(text)
            if not ai_data:
                self._move_to_errors(file_id, "AI analysis failed")
                return False
            
            # Save processing data with multipage info
            self._save_processing_data(file_id, ai_data, text, multipage_info)
            
            # Move to processing folder
            success = self._move_file(file_id, WORKFLOW_INBOX_FOLDER_ID, WORKFLOW_PROCESSING_FOLDER_ID)
            
            # Create preview copy
            if success:
                self._create_preview_copy(file_id, temp_path)
            
            # Cleanup
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
            return success
            
        except Exception as e:
            logger.error(f"Error processing single invoice {file_id}: {e}")
            return False
    
    def _process_multipage_document(self, file_id: str, temp_path: str, multipage_info: Dict) -> bool:
        """🔍 SERENA: Process document with multiple separate invoices"""
        try:
            contexts = multipage_info.get('contexts', [])
            total_invoices = len(contexts)
            
            logger.info(f"🔍 MULTIPAGE: Processing {total_invoices} separate invoices from {file_id[:8]}...")
            
            # Process each invoice context separately  
            for i, context in enumerate(contexts, 1):
                sub_file_id = f"{file_id}_{i}"
                
                logger.info(f"🔍 MULTIPAGE: Processing invoice {i} of {total_invoices} (ID: {sub_file_id[:12]}...)")
                
                # AI Analysis for this specific invoice
                ai_data = self._analyze_with_ai(context)
                if not ai_data:
                    logger.warning(f"⚠️ AI analysis failed for invoice {i}/{total_invoices}")
                    continue
                
                # Create sub-document info
                sub_multipage_info = {
                    'is_multipage': False,  # Each sub-document is treated as single invoice
                    'total_pages': 1,
                    'parent_file_id': file_id,
                    'sub_invoice_number': i,
                    'total_sub_invoices': total_invoices,
                    'context': context
                }
                
                # Save processing data for sub-document
                self._save_processing_data(sub_file_id, ai_data, context, sub_multipage_info)
                
                # Create preview copy for sub-document (reference to original)
                self._create_sub_document_preview(sub_file_id, file_id, temp_path, i)
            
            # Move original file to processing folder
            success = self._move_file(file_id, WORKFLOW_INBOX_FOLDER_ID, WORKFLOW_PROCESSING_FOLDER_ID)
            
            # Create main preview copy
            if success:
                self._create_preview_copy(file_id, temp_path)
            
            logger.info(f"✅ MULTIPAGE: Successfully processed {total_invoices} invoices from {file_id[:8]}...")
            return success
            
        except Exception as e:
            logger.error(f"Error processing multipage document: {e}")
            return False
    
    def _download_file(self, file_id: str) -> Optional[str]:
        """Download file to temporary location"""
        try:
            # 🔧 SERENA CRITICAL FIX: Get actual filename to preserve extension
            file_info = self.drive_service.files().get(
                fileId=file_id, 
                fields="name",
                supportsAllDrives=True
            ).execute()
            
            original_name = file_info.get('name', 'unknown.pdf')
            file_extension = os.path.splitext(original_name)[1] or '.pdf'
            
            logger.info(f"🔍 SERENA: Downloading {original_name} with extension {file_extension}")
            
            request = self.drive_service.files().get_media(fileId=file_id)
            temp_path = f"/tmp/dropzone_processing_{file_id}{file_extension}"  # 🔧 SERENA FIX: Use actual extension
            
            with io.FileIO(temp_path, 'wb') as file_handle:
                downloader = MediaIoBaseDownload(file_handle, request)
                done = False
                while not done:
                    status, done = downloader.next_chunk()
            
            logger.info(f"✅ SERENA: Downloaded to {temp_path}")
            return temp_path
            
        except Exception as e:
            logger.error(f"Error downloading file {file_id}: {e}")
            return None
    
    def _extract_text(self, file_path: str) -> Optional[str]:
        """Extract text from PDF and images using OCR"""
        try:
            from processors.pdf_processor import extract_text_from_document
            
            # 🔧 SERENA FIX: Pass filename to support JPG/PNG files in dropzone
            filename = os.path.basename(file_path)
            logger.info(f"🔍 SERENA: Extracting text from {filename}")
            
            result = extract_text_from_document(file_path, filename)
            
            # Handle both tuple and string returns
            if isinstance(result, tuple):
                return result[0] if result[0] else None
            return result if result else None
            
        except Exception as e:
            logger.error(f"Error extracting text: {e}")
            return None
    
    def _check_multipage(self, file_path: str) -> Optional[Dict]:
        """🚀 SERENA ENHANCED: Advanced multipage detection with ML-like decision making"""
        try:
            # 🚀 SERENA: Use enhanced multipage detector
            from services.enhanced_multipage_detector import enhanced_multipage_analysis
            
            logger.info(f"🔍 ENHANCED: Analyzing multipage structure for {file_path}")
            
            with open(file_path, 'rb') as f:
                is_multipage, contexts, error = enhanced_multipage_analysis(f)
                
                if error:
                    logger.warning(f"⚠️ Enhanced analysis error: {error}")
                    # Fallback to original system
                    logger.info("🔄 ENHANCED: Falling back to original system...")
                    try:
                        from services.invoice_page_merger import process_multipage_invoice
                        is_multipage, contexts, error = process_multipage_invoice(f)
                        
                        if error:
                            logger.error(f"❌ Both systems failed: {error}")
                            return None
                            
                    except Exception as fallback_error:
                        logger.error(f"❌ Fallback failed: {fallback_error}")
                        return None
                
                # Process results from enhanced detector
                if contexts and len(contexts) > 1:
                    # Multiple documents detected
                    logger.info(f"✅ ENHANCED: Multiple documents detected - {len(contexts)} separate invoices")
                    return {
                        'is_multipage': True,
                        'total_pages': len(contexts),  # Number of detected documents
                        'contexts': contexts
                    }
                elif contexts and len(contexts) == 1 and is_multipage:
                    # Single multipage document
                    logger.info(f"✅ ENHANCED: Single multipage document detected")
                    return {
                        'is_multipage': True,
                        'total_pages': 1,
                        'contexts': contexts
                    }
                else:
                    # Single page document
                    logger.info(f"📄 ENHANCED: Single page document")
                    return None
            
            return None
            
        except Exception as e:
            logger.warning(f"⚠️ Multipage check failed: {e}")
            return None
    
    def _analyze_with_ai(self, text: str) -> Optional[Dict]:
        """Analyze text with AI"""
        try:
            from services.openai_service import analyze_invoice_with_ai
            return analyze_invoice_with_ai(text)
        except Exception as e:
            logger.error(f"Error in AI analysis: {e}")
            return None
    
    def _move_file(self, file_id: str, from_folder: str, to_folder: str) -> bool:
        """Move file between folders"""
        try:
            # 🔧 SERENA FIX: For shared drives, must do atomic move (remove and add in same call)
            logger.info(f"🔄 SERENA: Moving file {file_id[:8]}... from {from_folder[:8]}... to {to_folder[:8]}...")
            
            result = self.drive_service.files().update(
                fileId=file_id,
                addParents=to_folder,
                removeParents=from_folder,
                fields='id,parents',
                supportsAllDrives=True
            ).execute()
            
            logger.info(f"✅ SERENA: File moved successfully, new parents: {result.get('parents', [])}")
            return True
            
        except Exception as e:
            error_msg = str(e)
            if "teamDrivesParentLimit" in error_msg:
                logger.warning(f"⚠️ SERENA: Shared drive detected, trying alternative move method...")
                try:
                    # Alternative: Get current parents and do proper atomic replacement
                    file_info = self.drive_service.files().get(
                        fileId=file_id,
                        fields='parents',
                        supportsAllDrives=True
                    ).execute()
                    
                    current_parents = file_info.get('parents', [])
                    logger.info(f"🔍 SERENA: Current parents: {current_parents}")
                    
                    # Remove from current parents and add to new one atomically
                    result = self.drive_service.files().update(
                        fileId=file_id,
                        addParents=to_folder,
                        removeParents=','.join(current_parents),
                        fields='id,parents',
                        supportsAllDrives=True
                    ).execute()
                    
                    logger.info(f"✅ SERENA: Alternative move successful, new parents: {result.get('parents', [])}")
                    return True
                    
                except Exception as e2:
                    logger.error(f"❌ SERENA: Alternative move also failed: {e2}")
                    return False
            else:
                logger.error(f"❌ SERENA: Move failed with error: {e}")
                return False
    
    def _move_to_errors(self, file_id: str, error_msg: str):
        """Move file to errors folder"""
        self._move_file(file_id, WORKFLOW_INBOX_FOLDER_ID, WORKFLOW_ERRORS_FOLDER_ID)
        logger.error(f"File {file_id} moved to errors: {error_msg}")
    
    def _create_preview_copy(self, file_id: str, temp_path: str):
        """Create preview copy in /tmp/"""
        try:
            # 🔧 SERENA FIX: Preserve original extension for preview
            file_extension = os.path.splitext(temp_path)[1] or '.pdf'
            preview_path = f"/tmp/dropzone_{file_id}{file_extension}"
            shutil.copy2(temp_path, preview_path)
            logger.info(f"✅ SERENA: Created preview copy: {preview_path}")
        except Exception as e:
            logger.error(f"Error creating preview copy: {e}")
    
    def _create_sub_document_preview(self, sub_file_id: str, parent_file_id: str, temp_path: str, invoice_number: int):
        """🔍 SERENA: Create preview copy for sub-document (individual invoice)"""
        try:
            # Sub-documents reference the same original file
            file_extension = os.path.splitext(temp_path)[1] or '.pdf'
            sub_preview_path = f"/tmp/dropzone_{sub_file_id}{file_extension}"
            shutil.copy2(temp_path, sub_preview_path)
            logger.info(f"✅ MULTIPAGE: Created sub-document preview: {sub_preview_path} (invoice {invoice_number})")
        except Exception as e:
            logger.error(f"Error creating sub-document preview: {e}")
    
    def _get_sub_documents(self) -> List[Dict]:
        """🔍 SERENA: Find and process sub-documents (separate invoices from multipage files)"""
        sub_documents = []
        
        try:
            # Search for sub-document processing files
            import glob
            sub_doc_pattern = "/tmp/dropzone_data_*_*.json"
            sub_doc_files = glob.glob(sub_doc_pattern)
            
            for sub_doc_file in sub_doc_files:
                try:
                    # Extract sub_file_id from filename
                    filename = os.path.basename(sub_doc_file)
                    sub_file_id = filename.replace('dropzone_data_', '').replace('.json', '')
                    
                    # Load sub-document data
                    with open(sub_doc_file, 'r', encoding='utf-8') as f:
                        processing_data = json.load(f)
                    
                    ai_data = processing_data.get('parsed_data', processing_data.get('ai_data', {}))
                    multipage_info = processing_data.get('multipage_info', {})
                    
                    # Check if this is a sub-document
                    if 'parent_file_id' in multipage_info:
                        parent_id = multipage_info['parent_file_id']
                        invoice_num = multipage_info.get('sub_invoice_number', 1)
                        total_invoices = multipage_info.get('total_sub_invoices', 1)
                        
                        # Build display name
                        display_name = f"Faktura {invoice_num} z {total_invoices}"
                        
                        # Get original filename from parent
                        try:
                            # Try to get parent file info from Google Drive
                            parent_file = self.drive_service.files().get(
                                fileId=parent_id,
                                fields='name',
                                supportsAllDrives=True
                            ).execute()
                            original_name = parent_file.get('name', f'dokument_{parent_id[:8]}...')
                        except:
                            original_name = f"dokument_{parent_id[:8]}..."
                        
                        # Check for duplicates (simplified)
                        numer_faktury = ai_data.get('numer_faktury', '')
                        
                        file_info = {
                            'id': sub_file_id,
                            'file_id': sub_file_id,
                            'name': f"{display_name} - {original_name}",
                            'filename': f"{display_name} - {original_name}",
                            'created': processing_data.get('processed_at', ''),
                            'modified': processing_data.get('processed_at', ''),
                            'status': self._get_file_status(sub_file_id),
                            'status_display': '⏳ Oczekuje na edycję',
                            'preview_path': f"/tmp/dropzone_{sub_file_id}.pdf",
                            # AI data
                            'kontrahent': ai_data.get('kontrahent', 'Nieznany'),
                            'kwota_brutto': ai_data.get('brutto', 0.00),
                            'numer_faktury': numer_faktury,
                            'ai_data': ai_data,
                            'is_duplicate_number': False,  # TODO: Add duplicate check for sub-docs
                            'has_duplicates': False,
                            'duplicate_confidence': 0.0,
                            # Multipage info
                            'is_multipage': False,  # Sub-documents are single invoices
                            'total_pages': 1,
                            'multipage_info': multipage_info,
                            'is_sub_document': True,
                            'parent_file_id': parent_id,
                            'sub_invoice_number': invoice_num,
                            'total_sub_invoices': total_invoices,
                            'can_edit': True,
                            'needs_processing': False,
                            'editor_url': f"/editor?source=dropzone&id=dropzone_{sub_file_id}"
                        }
                        
                        sub_documents.append(file_info)
                        logger.info(f"✅ MULTIPAGE: Found sub-document {display_name} from {parent_id[:8]}...")
                        
                except Exception as e:
                    logger.error(f"Error processing sub-document file {sub_doc_file}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error searching for sub-documents: {e}")
        
        return sub_documents
    
    def _save_processing_data(self, file_id: str, ai_data: Dict, text: str, multipage_info: Optional[Dict] = None):
        """Save processing data for editor with multipage information"""
        data = {
            'file_id': file_id,
            'ai_data': ai_data,
            'extracted_text': text[:1000],  # Limit text size
            'processed_at': datetime.now().isoformat(),
            'status': 'ready_for_edit'
        }
        
        # 🔍 SERENA: Add multipage information if detected
        if multipage_info:
            data['multipage_info'] = multipage_info
            data['is_multipage'] = multipage_info.get('is_multipage', False)
            data['total_pages'] = multipage_info.get('total_pages', 1)
            logger.info(f"🔍 MULTIPAGE: Saved multipage info for {file_id[:8]}... - {data['total_pages']} pages")
        
        processing_file = f"/tmp/dropzone_data_{file_id}.json"
        try:
            with open(processing_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Error saving processing data: {e}")
    
    def move_to_final_destination(self, file_id: str, lp_number: str, kontrahent: str, kwota_brutto: float) -> Tuple[bool, str]:
        """
        🔧 SERENA FIX: Move file from processing to target folder with proper naming
        
        Args:
            file_id: Google Drive file ID
            lp_number: Invoice LP number
            kontrahent: Contractor name
            kwota_brutto: Gross amount
            
        Returns:
            Tuple[bool, str]: (success, drive_link)
        """
        logger.info(f"🚀 DETAILED LOG: Starting move_to_final_destination")
        logger.info(f"   📋 Input params: file_id={file_id}, lp={lp_number}, kontrahent={kontrahent}, brutto={kwota_brutto}")
        
        try:
            # Get file info
            logger.info(f"   📂 Getting file info from Drive...")
            file_info = self.drive_service.files().get(
                fileId=file_id, 
                fields="name,parents",
                supportsAllDrives=True
            ).execute()
            
            original_name = file_info.get('name', 'unknown.pdf')
            current_parents = file_info.get('parents', [])
            
            logger.info(f"   📄 File info: name='{original_name}', parents={current_parents}")
            logger.info(f"   📁 Expected processing folder: {WORKFLOW_PROCESSING_FOLDER_ID}")
            logger.info(f"   📁 Target folder: {WORKFLOW_TARGET_FOLDER_ID}")
            logger.info(f"   📁 Processed folder: {WORKFLOW_PROCESSED_FOLDER_ID}")
            
            # Clean contractor name for filename (remove special chars)
            clean_kontrahent = kontrahent[:30]  # Max 30 chars
            for char in ['/', '\\', ':', '*', '?', '"', '<', '>', '|']:
                clean_kontrahent = clean_kontrahent.replace(char, '')
            
            # 🔧 v1.46.10: Zachowaj oryginalne rozszerzenie zamiast wymuszania .pdf
            import os
            original_extension = os.path.splitext(original_name)[1].lower()
            if not original_extension:
                original_extension = '.pdf'  # Fallback tylko jeśli brak rozszerzenia
            
            # Create new filename with ORIGINAL extension: LP_KONTRAHENT_KWOTAzl.jpg/.pdf/.heic
            new_filename = f"{lp_number}_{clean_kontrahent}_{int(kwota_brutto)}zl{original_extension}"
            
            logger.info(f"   📝 New filename: '{new_filename}'")
            logger.info(f"🎯 Moving file {file_id}: {original_name} → {new_filename}")
            
            # Check if file is actually in processing folder
            if WORKFLOW_PROCESSING_FOLDER_ID not in current_parents:
                logger.warning(f"⚠️  WARNING: File is NOT in processing folder!")
                logger.warning(f"   Current parents: {current_parents}")
                logger.warning(f"   Expected parent: {WORKFLOW_PROCESSING_FOLDER_ID}")
                # If file is not in processing, we need to handle it differently
                # It might be in the target folder already (if saved directly from editor)
                if WORKFLOW_TARGET_FOLDER_ID in current_parents:
                    logger.info(f"   ℹ️ File already in target folder, skipping move")
                    # Just rename it
                    rename_result = self.drive_service.files().update(
                        fileId=file_id,
                        body={'name': new_filename},
                        fields='id,name,webViewLink',
                        supportsAllDrives=True
                    ).execute()
                    drive_link = rename_result.get('webViewLink', f"https://drive.google.com/file/d/{file_id}/view")
                    logger.info(f"✅ File renamed in target folder: {new_filename}")
                    return True, drive_link
            
            # First, create backup in processed folder
            logger.info(f"   🔄 Step 1: Creating backup copy in processed folder...")
            try:
                # Copy file instead of moving (to keep it in processing if needed)
                copy_body = {
                    'name': f"backup_{new_filename}",
                    'parents': [WORKFLOW_PROCESSED_FOLDER_ID]
                }
                
                copy_result = self.drive_service.files().copy(
                    fileId=file_id,
                    body=copy_body,
                    supportsAllDrives=True
                ).execute()
                logger.info(f"   ✅ Backup copy created with ID: {copy_result.get('id')}")
            except Exception as e:
                logger.error(f"   ❌ Failed to create backup: {e}")
                logger.error(f"   🔍 Exception type: {type(e).__name__}")
                logger.error(f"   🔍 Exception details: {str(e)}")
                # Continue anyway - backup is not critical
            
            # Then move to target folder and rename
            logger.info(f"   🔄 Step 2: Moving to target folder...")
            try:
                # Move from processing to target folder
                move_result = self.drive_service.files().update(
                    fileId=file_id,
                    addParents=WORKFLOW_TARGET_FOLDER_ID,
                    removeParents=WORKFLOW_PROCESSING_FOLDER_ID if WORKFLOW_PROCESSING_FOLDER_ID in current_parents else ','.join(current_parents),
                    fields='id,name,parents',
                    supportsAllDrives=True
                ).execute()
                
                logger.info(f"   ✅ Moved to target folder")
                
                # Then rename the file in separate call
                logger.info(f"   🔄 Step 3: Renaming file to: {new_filename}")
                rename_result = self.drive_service.files().update(
                    fileId=file_id,
                    body={'name': new_filename},
                    fields='id,name,webViewLink,parents',
                    supportsAllDrives=True
                ).execute()
                
                final_parents = rename_result.get('parents', [])
                final_name = rename_result.get('name', 'unknown')
                drive_link = rename_result.get('webViewLink', f"https://drive.google.com/file/d/{file_id}/view")
                
                logger.info(f"   ✅ Final move completed!")
                logger.info(f"   📁 Final parents: {final_parents}")  
                logger.info(f"   📝 Final name: '{final_name}'")
                logger.info(f"   🔗 Drive link: {drive_link}")
                logger.info(f"✅ SUCCESS: File moved to target folder with name: {new_filename}")
                
                return True, drive_link
                
            except Exception as e:
                logger.error(f"   ❌ Failed to move to target folder: {e}")
                logger.error(f"   🔍 Exception type: {type(e).__name__}")
                logger.error(f"   🔍 Exception details: {str(e)}")
                
                # Try to move back to processing if target move failed
                logger.info(f"   🔄 Attempting rollback to processing folder...")
                try:
                    rollback_result = self.drive_service.files().update(
                        fileId=file_id,
                        addParents=WORKFLOW_PROCESSING_FOLDER_ID,
                        removeParents=WORKFLOW_PROCESSED_FOLDER_ID,
                        fields='id,parents',
                        supportsAllDrives=True
                    ).execute()
                    logger.info(f"   ✅ Rollback successful - parents: {rollback_result.get('parents', [])}")
                except Exception as rollback_e:
                    logger.error(f"   ❌ Rollback failed: {rollback_e}")
                
                return False, f"Target move failed: {str(e)}"
                
        except Exception as e:
            logger.error(f"❌ FATAL ERROR in move_to_final_destination: {e}")
            logger.error(f"🔍 Exception type: {type(e).__name__}")
            logger.error(f"🔍 Exception details: {str(e)}")
            import traceback
            logger.error(f"🔍 Full traceback: {traceback.format_exc()}")
            return False, f"Fatal error: {str(e)}"
    
    def _get_current_queue_size(self) -> int:
        """Get current processing queue size"""
        try:
            results = self.drive_service.files().list(
                q=f"'{WORKFLOW_PROCESSING_FOLDER_ID}' in parents and trashed=false",
                fields="files(id)",
                supportsAllDrives=True,
                includeItemsFromAllDrives=True
            ).execute()
            return len(results.get('files', []))
        except:
            return 0
    
    def _load_cache(self) -> Dict:
        """Load cache from file"""
        try:
            if os.path.exists(self.cache_file):
                with open(self.cache_file, 'r') as f:
                    return json.load(f)
        except:
            pass
        return {}
    
    def _save_cache(self, cache: Dict):
        """Save cache to file"""
        try:
            with open(self.cache_file, 'w') as f:
                json.dump(cache, f)
        except Exception as e:
            logger.error(f"Error saving cache: {e}")
    
    def _check_invoice_number_duplicate(self, numer_faktury: str) -> bool:
        """
        🔍 SERENA: Check if invoice number already exists in database
        
        Args:
            numer_faktury: Invoice number to check
            
        Returns:
            bool: True if duplicate exists, False otherwise
        """
        if not numer_faktury or numer_faktury == 'Brak':
            return False
            
        try:
            from services.database_service import get_database_service
            db_service = get_database_service()
            
            with db_service.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT COUNT(*) as count FROM faktury WHERE numer_faktury = ? AND numer_faktury != ''",
                    (numer_faktury,)
                )
                
                result = cursor.fetchone()
                count = result['count'] if result else 0
                
                logger.info(f"🔍 SERENA DUPLICATE CHECK: '{numer_faktury}' found {count} times in database")
                
                return count > 0
                
        except Exception as e:
            logger.error(f"❌ SERENA: Error checking invoice number duplicate: {e}")
            return False  # Return False on error to avoid false positives
    
    def upload_file_to_folder(self, file_content: bytes, filename: str, folder_id: str) -> Dict:
        """
        🚀 SERENA: Upload file to specific Google Drive folder
        
        Args:
            file_content: File content as bytes
            filename: Name for the uploaded file  
            folder_id: Target Google Drive folder ID
            
        Returns:
            Dict with success status and file_id if successful
        """
        try:
            if not self.drive_service:
                return {'success': False, 'error': 'Google Drive service not available'}
                
            logger.info(f"📥 UPLOAD: Uploading {filename} to folder {folder_id}")
            
            # Create temporary file
            with tempfile.NamedTemporaryFile(delete=False) as temp_file:
                temp_file.write(file_content)
                temp_path = temp_file.name
            
            try:
                # Determine MIME type based on file extension
                mime_type = 'application/pdf'
                if filename.lower().endswith(('.jpg', '.jpeg')):
                    mime_type = 'image/jpeg'
                elif filename.lower().endswith('.png'):
                    mime_type = 'image/png'
                elif filename.lower().endswith(('.heic', '.heif')):
                    mime_type = 'image/heic'
                
                # Upload file metadata
                file_metadata = {
                    'name': filename,
                    'parents': [folder_id]
                }
                
                # Create MediaFileUpload object
                media = MediaFileUpload(temp_path, mimetype=mime_type)
                
                # Upload to Google Drive
                result = self.drive_service.files().create(
                    body=file_metadata,
                    media_body=media,
                    fields='id,name',
                    supportsAllDrives=True
                ).execute()
                
                file_id = result.get('id')
                logger.info(f"✅ UPLOAD: Successfully uploaded {filename} with ID {file_id}")
                
                return {
                    'success': True,
                    'file_id': file_id,
                    'filename': filename,
                    'folder_id': folder_id
                }
                
            finally:
                # Clean up temporary file
                try:
                    os.unlink(temp_path)
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"❌ UPLOAD: Failed to upload {filename}: {e}")
            return {
                'success': False,
                'error': f'Upload failed: {str(e)}'
            }
    
    def move_file_to_folder(self, file_id: str, target_folder_id: str) -> bool:
        """
        🔧 SERENA FIX: Move file to specified folder (for mark-duplicate API)
        
        Args:
            file_id: Google Drive file ID
            target_folder_id: Target folder ID
            
        Returns:
            bool: True if success, False otherwise
        """
        try:
            logger.info(f"🔄 MOVE FILE: Moving {file_id} to folder {target_folder_id}")
            
            # Get current file info
            file_info = self.drive_service.files().get(
                fileId=file_id,
                fields="parents",
                supportsAllDrives=True
            ).execute()
            
            current_parents = file_info.get('parents', [])
            logger.info(f"   📁 Current parents: {current_parents}")
            
            # Move file by updating parents
            result = self.drive_service.files().update(
                fileId=file_id,
                addParents=target_folder_id,
                removeParents=','.join(current_parents),
                fields='id,parents',
                supportsAllDrives=True
            ).execute()
            
            new_parents = result.get('parents', [])
            logger.info(f"   📁 New parents: {new_parents}")
            logger.info(f"✅ MOVE FILE: Successfully moved to {target_folder_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ MOVE FILE: Error moving file {file_id}: {e}")
            return False
    
    def cleanup_old_files(self, max_age_hours: int = 168):  # 7 days = 168 hours
        """Cleanup old temporary files"""
        try:
            cutoff_time = time.time() - (max_age_hours * 3600)
            temp_dir = "/tmp"
            
            for filename in os.listdir(temp_dir):
                if filename.startswith('dropzone_'):
                    filepath = os.path.join(temp_dir, filename)
                    try:
                        if os.path.getmtime(filepath) < cutoff_time:
                            os.remove(filepath)
                            logger.info(f"Cleaned up old file: {filename}")
                    except:
                        continue
                        
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    def check_inbox_for_new_files_no_limit(self) -> List[str]:
        """Check inbox for new files WITHOUT queue limits - for manual processing"""
        try:
            results = self.drive_service.files().list(
                q=f"'{WORKFLOW_INBOX_FOLDER_ID}' in parents and trashed=false",
                fields="files(id,name)",
                pageSize=20,  # Higher limit for manual processing
                supportsAllDrives=True,
                includeItemsFromAllDrives=True
            ).execute()
            
            files = results.get('files', [])
            return [f['id'] for f in files]
            
        except Exception as e:
            logger.error(f"Error checking inbox (no limit): {e}")
            return []

    def process_inbox_manually(self) -> dict:
        """🔧 SERENA FIX: Manual processing trigger WITHOUT LIMITS for API compatibility"""
        try:
            new_files = self.check_inbox_for_new_files_no_limit()  # NAPRAWIONO: bez limitów dla ręcznego sprawdzania
            processed = 0
            for file_id in new_files:
                if self.process_file(file_id):
                    processed += 1
            return {'processed': processed, 'found': len(new_files)}
        except Exception as e:
            logger.error(f"Error in manual processing: {e}")
            return {'processed': 0, 'found': 0, 'error': str(e)}
    
    def find_similar_invoices(self, file_id: str) -> list:
        """🔧 SERENA FIX: Find similar invoices stub for API compatibility"""
        try:
            # This is a simplified implementation - in full version would use duplicate detection
            return []
        except Exception as e:
            logger.error(f"Error finding similar invoices: {e}")
            return []
    
    def reprocess_error_files(self) -> dict:
        """🔧 SERENA FIX: Reprocess error files stub for API compatibility"""
        try:
            # This would move files from errors back to inbox for reprocessing
            return {'queued': 0, 'message': 'Feature not implemented in simplified manager'}
        except Exception as e:
            logger.error(f"Error reprocessing errors: {e}")
            return {'queued': 0, 'error': str(e)}
    
    def clear_processing_cache(self) -> dict:
        """🔧 SERENA FIX: Clear processing cache stub for API compatibility"""
        try:
            # This would clear temp files and cache
            self.cleanup_old_files(max_age_hours=0)  # Clean all files
            return {'cleared_items': 0, 'message': 'Temporary files cleaned'}
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")
            return {'cleared_items': 0, 'error': str(e)}

# Global instance
_dropzone_manager = None

def get_dropzone_manager():
    """Get singleton dropzone manager instance"""
    global _dropzone_manager
    if _dropzone_manager is None:
        _dropzone_manager = SimpleDropzoneManager()
    return _dropzone_manager

# Backwards compatibility wrappers for old interface
dropzone_manager = get_dropzone_manager()

def check_and_process_new_files(skip_move: bool = False):
    """Backwards compatibility wrapper
    
    Args:
        skip_move: If True, don't move files between folders (for testing)
                  Currently ignored in simplified implementation
    """
    manager = get_dropzone_manager()
    new_files = manager.check_inbox_for_new_files()
    processed_count = 0
    
    for file_id in new_files:
        if manager.process_file(file_id):
            processed_count += 1
        else:
            break  # Stop on error
    
    return processed_count

def get_dropzone_stats():
    """Backwards compatibility wrapper"""
    manager = get_dropzone_manager()
    return manager.get_folder_stats()

class DropzoneManager:
    """Backwards compatibility class"""
    def __init__(self):
        self._manager = get_dropzone_manager()
    
    def get_folder_stats(self):
        return self._manager.get_folder_stats()
    
    def get_processing_files(self, page=1, limit=10):
        return self._manager.get_processing_files(page, limit)
    
    def check_and_process_new_files(self, skip_move: bool = False):
        """Check and process new files - compatibility method for API"""
        return check_and_process_new_files(skip_move=skip_move)
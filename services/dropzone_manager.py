#!/usr/bin/env python3
# 🔄 DROPZONE MANAGER - Google Drive Workflow Automation
# Handles: inbox → processing → processed/errors

import os
import time
import logging
import tempfile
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

# Services
from processors.pdf_processor import extract_text_from_document

def _import_ai_service():
    """Lazy import AI service to avoid dependency issues"""
    try:
        from services.openai_service import analyze_invoice_with_ai
        return analyze_invoice_with_ai
    except ImportError as e:
        logger.warning(f"⚠️ OpenAI service not available: {e}")
        return None

logger = logging.getLogger(__name__)

class DropzoneManager:
    def __init__(self):
        self.drive_service = None
        self._initialize_drive()
    
    def _initialize_drive(self):
        """Initialize Google Drive API"""
        try:
            if not os.path.exists(GOOGLE_CREDENTIALS_PATH):
                logger.error("❌ Google credentials not found")
                return
            
            credentials = Credentials.from_service_account_file(
                GOOGLE_CREDENTIALS_PATH, 
                scopes=GOOGLE_DRIVE_SCOPES
            )
            
            self.drive_service = build('drive', 'v3', credentials=credentials)
            logger.info("✅ Dropzone Manager: Google Drive initialized")
            
        except Exception as e:
            logger.error(f"❌ Dropzone Manager init error: {e}")
    
    def check_inbox_for_new_files(self, hours_back: int = 24) -> List[Dict]:
        """
        Check workflow/inbox for new files
        Returns list of new files to process
        """
        if not self.drive_service:
            return []
        
        try:
            # Calculate time threshold (files newer than X hours)
            time_threshold = datetime.now() - timedelta(hours=hours_back)
            time_iso = time_threshold.isoformat() + 'Z'
            
            # Query for files in inbox folder, newer than threshold
            query = (
                f"'{WORKFLOW_INBOX_FOLDER_ID}' in parents "
                f"and createdTime > '{time_iso}' "
                f"and mimeType = 'application/pdf'"
            )
            
            result = self.drive_service.files().list(
                q=query,
                fields="files(id,name,createdTime,size)",
                supportsAllDrives=True,
                includeItemsFromAllDrives=True
            ).execute()
            
            files = result.get('files', [])
            logger.info(f"📋 Found {len(files)} new files in inbox")
            
            return files
            
        except Exception as e:
            logger.error(f"❌ Error checking inbox: {e}")
            return []
    
    def move_file_to_folder(self, file_id: str, target_folder_id: str) -> bool:
        """Move file from current location to target folder"""
        try:
            logger.info(f"🔄 Attempting to move file {file_id} to folder {target_folder_id}")
            
            # Get current file metadata
            file = self.drive_service.files().get(
                fileId=file_id,
                fields='parents,name,driveId',
                supportsAllDrives=True
            ).execute()
            
            current_parents = file.get('parents', [])
            file_name = file.get('name', 'unknown')
            drive_id = file.get('driveId')
            
            logger.info(f"📋 File '{file_name}' current parents: {current_parents}")
            logger.info(f"📋 Drive ID: {drive_id}")
            
            # Method 1: Try standard move
            try:
                self.drive_service.files().update(
                    fileId=file_id,
                    addParents=target_folder_id,
                    removeParents=','.join(current_parents),
                    supportsAllDrives=True
                ).execute()
                
                logger.info(f"✅ Successfully moved file {file_name} to folder {target_folder_id}")
                return True
                
            except Exception as move_error:
                logger.warning(f"⚠️ Standard move failed: {move_error}")
                logger.warning(f"⚠️ Move error type: {type(move_error).__name__}")
                
                # Method 2: Try copy + delete (if move doesn't work)
                logger.info("🔄 Trying copy + delete approach...")
                
                try:
                    # Copy file to target folder
                    copied_file = self.drive_service.files().copy(
                        fileId=file_id,
                        body={
                            'name': file_name,
                            'parents': [target_folder_id]
                        },
                        supportsAllDrives=True
                    ).execute()
                    
                    logger.info(f"✅ File copied successfully, new ID: {copied_file.get('id')}")
                    
                    # Delete original file
                    self.drive_service.files().delete(
                        fileId=file_id,
                        supportsAllDrives=True
                    ).execute()
                    
                    logger.info(f"✅ Successfully copied and deleted file {file_name}")
                    return True
                    
                except Exception as copy_error:
                    logger.error(f"❌ Copy + delete also failed: {copy_error}")
                    logger.error(f"❌ Copy error type: {type(copy_error).__name__}")
                    raise copy_error
            
        except Exception as e:
            logger.error(f"❌ Error moving file {file_id}: {str(e)}")
            logger.error(f"❌ Error type: {type(e).__name__}")
            return False
    
    def download_file_from_drive(self, file_id: str, filename: str) -> Optional[str]:
        """Download file from Drive to temporary location"""
        try:
            # Create temp file path
            temp_dir = tempfile.mkdtemp()
            temp_path = os.path.join(temp_dir, filename)
            
            # Download file
            request = self.drive_service.files().get_media(
                fileId=file_id,
                supportsAllDrives=True
            )
            
            with open(temp_path, 'wb') as temp_file:
                downloader = MediaIoBaseDownload(temp_file, request)
                done = False
                while done is False:
                    status, done = downloader.next_chunk()
            
            logger.info(f"📥 Downloaded {filename} to {temp_path}")
            return temp_path
            
        except Exception as e:
            logger.error(f"❌ Error downloading file {file_id}: {e}")
            return None
    
    def process_dropzone_file(self, file_info: Dict, skip_move: bool = False) -> Tuple[bool, str, Optional[Dict]]:
        """
        Complete file processing workflow
        Returns: (success, message, invoice_data)
        """
        file_id = file_info['id']
        filename = file_info['name']
        
        try:
            logger.info(f"🔄 Processing dropzone file: {filename} (skip_move={skip_move})")
            
            # Step 1: Move to processing folder (optional)
            if not skip_move:
                if not self.move_file_to_folder(file_id, WORKFLOW_PROCESSING_FOLDER_ID):
                    return False, "Failed to move to processing folder", None
            else:
                logger.info("⏭️ Skipping move to processing folder")
            
            # Step 2: Download file
            temp_path = self.download_file_from_drive(file_id, filename)
            if not temp_path:
                self.move_file_to_folder(file_id, WORKFLOW_ERRORS_FOLDER_ID)
                return False, "Failed to download file", None
            
            # Step 3: Extract text (OCR)
            try:
                # Open file and pass file object to extract_text_from_document
                with open(temp_path, 'rb') as file_obj:
                    extraction_result = extract_text_from_document(file_obj, filename)
                
                # Handle tuple return (text, metadata) or just text
                if isinstance(extraction_result, tuple):
                    extracted_text, metadata = extraction_result
                    logger.info(f"📄 OCR metadata: {metadata}")
                else:
                    extracted_text = extraction_result
                
                if not extracted_text or len(extracted_text.strip()) < 50:
                    raise Exception("Insufficient text extracted")
                
                logger.info(f"📄 Extracted {len(extracted_text)} characters from {filename}")
                
            except Exception as ocr_error:
                logger.error(f"❌ OCR failed for {filename}: {ocr_error}")
                self.move_file_to_folder(file_id, WORKFLOW_ERRORS_FOLDER_ID)
                return False, f"OCR failed: {ocr_error}", None
            
            # Step 4: Copy file to /tmp for preview
            preview_filename = f"dropzone_{file_id}.pdf"
            preview_path = f"/tmp/{preview_filename}"
            
            try:
                shutil.copy2(temp_path, preview_path)
                logger.info(f"📄 Copied file for preview: {preview_path}")
            except Exception as copy_error:
                logger.warning(f"⚠️ Failed to copy file for preview: {copy_error}")
                preview_filename = None
            
            # Step 5: AI Analysis (with lazy import)
            try:
                analyze_invoice_with_ai = _import_ai_service()
                if analyze_invoice_with_ai:
                    invoice_data = analyze_invoice_with_ai(extracted_text)
                    if not invoice_data or not invoice_data.get('kontrahent'):
                        # Show OCR text for manual inspection
                        logger.warning(f"⚠️ AI analysis failed for {filename}")
                        logger.info(f"📄 OCR text preview: {extracted_text[:500]}...")
                else:
                    # AI service not available, create minimal data structure
                    logger.warning(f"⚠️ AI service not available, using OCR only for {filename}")
                    invoice_data = {
                        'kontrahent': 'OCR Only - Requires Manual Review',
                        'numer_faktury': '',
                        'kwota_brutto': 0.0,
                        'data_wystawienia': '',
                        'status_platnosci': 'Nieopłacona',
                        'kategoria': '',
                        'lokal': ''
                    }
                    
                    # Create minimal data with OCR text for manual editing
                    invoice_data = {
                        'kontrahent': f'[OCR] {filename[:30]}',
                        'numer_faktury': f'OCR/{int(time.time())}',
                        'kwota_brutto': 0.00,
                        'kwota_netto': 0.00,
                        'vat': 0.00,
                        'status_platnosci': 'Nieopłacona',
                        'data_wystawienia': '2025-08-03',
                        'nip': '',
                        'opis': f'Manual edit required - OCR text available',
                        'ocr_text_preview': extracted_text[:1000],
                        'needs_manual_edit': True
                    }
                
            except Exception as ai_error:
                logger.error(f"❌ AI analysis failed for {filename}: {ai_error}")
                self.move_file_to_folder(file_id, WORKFLOW_ERRORS_FOLDER_ID)
                return False, f"AI analysis failed: {ai_error}", None
            
            # Step 6: Store invoice data for later access
            try:
                # Save invoice data to a JSON file for cross-session access
                import json
                dropzone_data_file = os.path.join(UPLOAD_FOLDER, 'dropzone_processed.json')
                
                # Load existing data
                if os.path.exists(dropzone_data_file):
                    with open(dropzone_data_file, 'r') as f:
                        all_data = json.load(f)
                else:
                    all_data = {}
                
                # Add/update this file's data
                all_data[file_id] = {
                    'file_id': file_id,
                    'filename': filename,
                    'invoice_data': invoice_data,
                    'preview_file': preview_filename,
                    'processed_at': time.time()
                }
                
                # Save back
                with open(dropzone_data_file, 'w') as f:
                    json.dump(all_data, f, indent=2, ensure_ascii=False)
                    
                logger.info(f"💾 Saved invoice data to dropzone_processed.json")
            except Exception as save_error:
                logger.warning(f"⚠️ Failed to save invoice data: {save_error}")
            
            # Step 7: HOLD in processing folder - wait for user editing
            if not skip_move:
                # File stays in processing folder until user saves it
                # Then will be moved to target folder via separate call
                success_message = f"Successfully processed {filename} - ready for editing"
            else:
                success_message = f"Successfully processed {filename} (file left in inbox)"
            
            # Cleanup temp file
            try:
                shutil.rmtree(os.path.dirname(temp_path))
            except:
                pass
            
            logger.info(f"✅ Successfully processed dropzone file: {filename}")
            return True, success_message, invoice_data
                
        except Exception as e:
            logger.error(f"❌ Unexpected error processing {filename}: {e}")
            # Try to move to errors folder
            try:
                self.move_file_to_folder(file_id, WORKFLOW_ERRORS_FOLDER_ID)
            except:
                pass
            return False, f"Processing error: {e}", None
    
    def get_folder_stats(self) -> Dict:
        """Get statistics for all workflow folders"""
        if not self.drive_service:
            return {}
        
        stats = {}
        folders = {
            'inbox': WORKFLOW_INBOX_FOLDER_ID,
            'processing': WORKFLOW_PROCESSING_FOLDER_ID,
            'processed': WORKFLOW_PROCESSED_FOLDER_ID,
            'errors': WORKFLOW_ERRORS_FOLDER_ID
        }
        
        for folder_name, folder_id in folders.items():
            try:
                # Add parameters to force fresh data and exclude trashed files
                # Also add timestamp to force cache refresh
                import time
                cache_buster = int(time.time())
                result = self.drive_service.files().list(
                    q=f"'{folder_id}' in parents and trashed=false",
                    fields="files(id,name)",
                    supportsAllDrives=True,
                    includeItemsFromAllDrives=True,
                    pageSize=100,
                    orderBy="modifiedTime desc"
                ).execute()
                
                files = result.get('files', [])
                # Double-check that files actually exist by trying to get metadata for first few
                actual_count = 0
                for file in files[:5]:  # Check first 5 files only
                    try:
                        self.drive_service.files().get(
                            fileId=file['id'],
                            fields='id',
                            supportsAllDrives=True
                        ).execute()
                        actual_count += 1
                    except:
                        # File doesn't exist, ignore in count
                        pass
                
                # If we checked files and they're all invalid, assume folder is empty
                if len(files) <= 5 and actual_count == 0:
                    stats[folder_name] = 0
                else:
                    stats[folder_name] = len(files)
                
            except Exception as e:
                logger.error(f"❌ Error getting stats for {folder_name}: {e}")
                stats[folder_name] = 0
        
        return stats
    
    def move_to_final_destination(self, file_id: str, lp_number: str = None, kontrahent: str = None, kwota_brutto: float = None) -> bool:
        """Move file from processing to main invoices folder and rename with invoice data"""
        try:
            logger.info(f"📁 Moving file {file_id} to final destination...")
            
            # Step 1: Get current file info
            file_metadata = self.drive_service.files().get(
                fileId=file_id,
                fields='name,parents',
                supportsAllDrives=True
            ).execute()
            
            current_name = file_metadata.get('name', 'unknown.pdf')
            logger.info(f"📄 Current filename: {current_name}")
            
            # Step 2: Generate new filename like manual upload
            if lp_number and kontrahent and kwota_brutto is not None:
                import re
                # Clean kontrahent name (same logic as google_drive.py)
                clean_kontrahent = re.sub(r'[^\w\s\-ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]', '', kontrahent)
                clean_kontrahent = clean_kontrahent.strip()[:35]
                clean_kontrahent = re.sub(r'\s+', '_', clean_kontrahent)
                
                if not clean_kontrahent:
                    clean_kontrahent = "NIEZNANY_KONTRAHENT"
                
                kwota_str = f"{kwota_brutto:.0f}zl" if kwota_brutto > 0 else "0zl"
                new_filename = f"{lp_number}_{clean_kontrahent}_{kwota_str}.pdf"
                
                logger.info(f"📝 New filename: {new_filename}")
                
                # Step 3: Update file name and move
                self.drive_service.files().update(
                    fileId=file_id,
                    body={'name': new_filename},
                    supportsAllDrives=True
                ).execute()
                
                logger.info(f"✅ File renamed to: {new_filename}")
            
            # Step 4: Move to target folder (main invoices)
            if self.move_file_to_folder(file_id, WORKFLOW_TARGET_FOLDER_ID):
                logger.info(f"✅ File moved to main invoices folder")
                
                # Step 5: Also copy to processed folder as backup
                try:
                    # Copy file to processed folder for backup (7-10 days)
                    copied_file = self.drive_service.files().copy(
                        fileId=file_id,
                        body={'parents': [WORKFLOW_PROCESSED_FOLDER_ID]},
                        supportsAllDrives=True
                    ).execute()
                    logger.info(f"✅ Backup copy created in processed folder")
                except Exception as copy_error:
                    logger.warning(f"⚠️ Failed to create backup in processed folder: {copy_error}")
                
                return True
            else:
                logger.error(f"❌ Failed to move file to main invoices folder")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error moving file to final destination: {e}")
            return False

# Global instance
dropzone_manager = DropzoneManager()

def check_and_process_new_files(skip_move: bool = False) -> Dict:
    """
    Main function to check inbox and process new files
    Returns summary of processed files
    skip_move: If True, don't move files between folders (for testing)
    """
    logger.info(f"🔍 Checking dropzone inbox for new files... (skip_move={skip_move})")
    
    # Get new files (check last 48 hours for testing)
    new_files = dropzone_manager.check_inbox_for_new_files(hours_back=48)
    
    if not new_files:
        logger.info("📭 No new files in dropzone inbox")
        return {
            'success': True,
            'message': 'No new files to process',
            'processed_count': 0,
            'files': []
        }
    
    processed_files = []
    success_count = 0
    
    for file_info in new_files:
        success, message, invoice_data = dropzone_manager.process_dropzone_file(file_info, skip_move=skip_move)
        
        result = {
            'filename': file_info['name'],
            'file_id': file_info['id'],
            'success': success,
            'message': message,
            'invoice_data': invoice_data
        }
        
        processed_files.append(result)
        
        if success:
            success_count += 1
            
            # Create session data for unified editor
            session_id = f"dropzone_{int(time.time())}_{file_info['id'][:8]}"
            
            # Store in a way that unified editor can access
            # (This would need session storage or database)
            logger.info(f"🎯 Dropzone file ready for editor: /editor?source=dropzone&id={session_id}")
    
    return {
        'success': True,
        'message': f'Processed {len(new_files)} files, {success_count} successful',
        'processed_count': len(new_files),
        'success_count': success_count,
        'files': processed_files
    }

def get_dropzone_stats() -> Dict:
    """Get current dropzone statistics"""
    return dropzone_manager.get_folder_stats()
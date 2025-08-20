#!/usr/bin/env python3
"""
Workflow Service - Orchestrator for Dropzone Processing
Coordinates DriveService, OCRService, AIService, and CacheService
"""

import os
import logging
from typing import List, Dict, Optional, Any
from enum import Enum

from .drive_service import DriveService, DriveServiceFactory
from .ocr_service import OCRService
from .ai_service import AIService  
from .cache_service import CacheService

logger = logging.getLogger(__name__)


def detect_actual_file_type(file_path: str) -> str:
    """
    Detekuje rzeczywisty typ pliku na podstawie zawartości (nagłówków), nie rozszerzenia
    
    Args:
        file_path: Ścieżka do pliku
        
    Returns:
        str: Rzeczywiste rozszerzenie pliku (.pdf, .jpg, .png, etc.)
    """
    try:
        with open(file_path, 'rb') as f:
            header = f.read(16)  # Czytamy pierwsze 16 bajtów
        
        # PDF: zaczyna się od %PDF-
        if header.startswith(b'%PDF-'):
            return '.pdf'
        
        # JPEG: zaczyna się od FF D8 FF
        if header.startswith(b'\xff\xd8\xff'):
            return '.jpg'
        
        # PNG: zaczyna się od 89 50 4E 47 0D 0A 1A 0A
        if header.startswith(b'\x89PNG\r\n\x1a\n'):
            return '.png'
        
        # GIF: zaczyna się od GIF87a lub GIF89a
        if header.startswith(b'GIF87a') or header.startswith(b'GIF89a'):
            return '.gif'
        
        # HEIC: może mieć różne nagłówki, sprawdzamy ftyp i HEIC
        if b'ftyp' in header and (b'heic' in header.lower() or b'heix' in header.lower()):
            return '.heic'
        
        # Fallback: jeśli nie rozpoznano, zwróć oryginalne rozszerzenie
        original_ext = os.path.splitext(file_path)[1].lower()
        logger.warning(f"⚠️ Nie rozpoznano typu pliku na podstawie zawartości, używam rozszerzenia: {original_ext}")
        return original_ext
        
    except Exception as e:
        logger.error(f"❌ Błąd detekcji typu pliku {file_path}: {e}")
        # Fallback do rozszerzenia w przypadku błędu
        return os.path.splitext(file_path)[1].lower()


class ProcessingStatus(Enum):
    """Status enum for file processing"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    READY_FOR_EDIT = "ready_for_edit"


class WorkflowService:
    """
    Orchestrates the entire dropzone workflow
    Coordinates multiple services to process files from inbox to ready-for-edit
    """
    
    def __init__(self, max_queue_size: int = 7):
        """
        Initialize workflow service with all required services
        
        Args:
            max_queue_size: Maximum number of files to process concurrently
        """
        self.max_queue_size = max_queue_size
        
        # Initialize services
        self.drive_service = DriveServiceFactory.create_dropzone_drive_service()
        self.ocr_service = OCRService()
        self.ai_service = AIService()
        self.cache_service = CacheService()
        
        # Folder configuration - should come from settings
        self._init_folder_config()
        
    def _init_folder_config(self):
        """Initialize folder configuration from settings"""
        from config.settings import (
            WORKFLOW_INBOX_FOLDER_ID,
            WORKFLOW_PROCESSING_FOLDER_ID, 
            WORKFLOW_PROCESSED_FOLDER_ID,
            WORKFLOW_TARGET_FOLDER_ID,
            WORKFLOW_ERRORS_FOLDER_ID
        )
        
        self.folders = {
            'inbox': WORKFLOW_INBOX_FOLDER_ID,
            'processing': WORKFLOW_PROCESSING_FOLDER_ID,
            'processed': WORKFLOW_PROCESSED_FOLDER_ID,
            'target': WORKFLOW_TARGET_FOLDER_ID,
            'errors': WORKFLOW_ERRORS_FOLDER_ID
        }
    
    def check_and_process_new_files(self, skip_move: bool = False) -> Dict[str, Any]:
        """
        Main workflow method - check inbox and process new files
        
        Args:
            skip_move: If True, don't move files (for testing)
            
        Returns:
            Dictionary with processing results
        """
        try:
            logger.info("🔄 Starting workflow - checking for new files...")
            
            # Check if queue is full
            current_queue_size = self._get_current_queue_size()
            if current_queue_size >= self.max_queue_size:
                logger.info(f"Queue full ({current_queue_size}/{self.max_queue_size}), skipping new files")
                return {
                    'success': True,
                    'processed_count': 0,
                    'message': f'Queue full ({current_queue_size}/{self.max_queue_size})',
                    'stats': self.get_folder_stats()
                }
            
            # Get new files from inbox
            available_slots = self.max_queue_size - current_queue_size
            new_files = self._get_new_files_from_inbox(limit=available_slots)
            
            if not new_files:
                logger.info("No new files found in inbox")
                return {
                    'success': True,
                    'processed_count': 0,
                    'message': 'No new files to process',
                    'stats': self.get_folder_stats()
                }
            
            # Process files
            processed_count = 0
            failed_files = []
            
            for file_info in new_files:
                try:
                    success = self._process_single_file(file_info, skip_move=skip_move)
                    if success:
                        processed_count += 1
                        logger.info(f"✅ Successfully processed: {file_info['name']}")
                    else:
                        failed_files.append(file_info['name'])
                        logger.warning(f"❌ Failed to process: {file_info['name']}")
                        
                except Exception as e:
                    logger.error(f"❌ Error processing {file_info['name']}: {e}")
                    failed_files.append(file_info['name'])
            
            # Cleanup old temp files
            cleaned_count = self.cache_service.cleanup_old_files()
            
            result = {
                'success': True,
                'processed_count': processed_count,
                'failed_count': len(failed_files),
                'failed_files': failed_files,
                'cleaned_files': cleaned_count,
                'stats': self.get_folder_stats()
            }
            
            logger.info(f"🔄 Workflow completed: {processed_count} processed, {len(failed_files)} failed")
            return result
            
        except Exception as e:
            logger.error(f"❌ Critical error in workflow: {e}")
            return {
                'success': False,
                'error': str(e),
                'processed_count': 0,
                'stats': self.get_folder_stats()
            }
    
    def _get_new_files_from_inbox(self, limit: int = 5) -> List[Dict]:
        """
        Get new files from inbox folder
        
        Args:
            limit: Maximum number of files to return
            
        Returns:
            List of file info dictionaries
        """
        return self.drive_service.list_files_in_folder(
            folder_id=self.folders['inbox'],
            fields="files(id,name,createdTime,modifiedTime)",
            page_size=min(limit, 5)  # Safety limit
        )
    
    def _process_single_file(self, file_info: Dict, skip_move: bool = False) -> bool:
        """
        Process a single file through the complete workflow
        
        Args:
            file_info: File information from Google Drive
            skip_move: If True, don't move files between folders
            
        Returns:
            True if processing successful, False otherwise
        """
        file_id = file_info['id']
        filename = file_info['name']
        
        logger.info(f"🔄 Processing file: {filename} (ID: {file_id})")
        
        try:
            # Step 1: Download file with proper extension
            temp_path = self.cache_service.get_temp_file_path(file_id, filename=filename)
            if not self.drive_service.download_file(file_id, temp_path):
                logger.error(f"Failed to download file {file_id}")
                if not skip_move:
                    self._move_to_errors(file_id, "Download failed")
                return False
            
            # Step 2: Extract text using appropriate processor based on ACTUAL file type (not extension)
            original_ext = os.path.splitext(filename)[1].lower()  # Rozszerzenie z nazwy pliku
            actual_ext = detect_actual_file_type(temp_path)       # Rzeczywisty typ na podstawie zawartości
            
            # Loguj różnicę jeśli wykryto niepoprawne rozszerzenie
            if original_ext != actual_ext:
                logger.warning(f"🚨 WYKRYTO NIEPOPRAWNE ROZSZERZENIE! Plik: {filename}")
                logger.warning(f"   Rozszerzenie w nazwie: {original_ext}")
                logger.warning(f"   Rzeczywisty typ pliku: {actual_ext}")
            
            # Używaj rzeczywistego typu pliku do procesowania
            file_ext = actual_ext
            
            if file_ext in ['.jpg', '.jpeg', '.png', '.heic']:
                # 🚀 SERENA FIX: Use original images for better OCR - skip heavy preprocessing
                logger.info(f"🖼️ SERENA: Processing as image (ORIGINAL): {filename}")
                logger.info("⚡ DROPZONE FAST MODE: Using original image without preprocessing for better OCR")
                try:
                    # Use original file directly - image processing was causing white/empty images
                    extracted_text = self.ocr_service.extract_text_from_pdf(temp_path)
                    if not extracted_text or len(extracted_text.strip()) < 50:
                        # Fallback to image processor only if original fails completely
                        logger.info("🔄 Original image OCR gave poor results, trying image processor...")
                        from processors.image_processor import process_image_for_ocr
                        extracted_text = process_image_for_ocr(temp_path)
                except ImportError:
                    logger.error("Image processor not available - using original file")
                    extracted_text = self.ocr_service.extract_text_from_pdf(temp_path)
            else:
                # Use PDF processor for PDFs and other documents
                logger.info(f"📄 SERENA: Processing as PDF: {filename}")
                extracted_text = self.ocr_service.extract_text_from_pdf(temp_path)
            
            if not extracted_text:
                logger.error(f"OCR failed for file {file_id} (format: {file_ext})")
                if not skip_move:
                    self._move_to_errors(file_id, "OCR failed")
                self.cache_service.cleanup_file(temp_path)
                return False
            
            logger.info(f"✅ OCR extracted {len(extracted_text)} characters from {filename}")
            
            # Step 3: AI analysis with enhanced classification
            # Prepare OCR data structure for Sequential Document Classification
            ocr_data = {
                'entities': {},  # Will be enhanced by future OCR improvements
                'amounts': {},   # Will be enhanced by future OCR improvements
                'text_length': len(extracted_text),
                'file_extension': file_ext,
                'filename': filename
            }
            
            ai_result = self.ai_service.analyze_invoice_text(extracted_text, ocr_data=ocr_data)
            if not ai_result:
                logger.error(f"AI analysis failed for file {file_id}")
                if not skip_move:
                    self._move_to_errors(file_id, "AI analysis failed")
                self.cache_service.cleanup_file(temp_path)
                return False
            
            logger.info(f"✅ AI analysis completed for {filename}")
            
            # Step 3.5: Check for duplicates during processing
            duplicate_result = self._check_duplicates_during_processing(ai_result, file_id)
            if duplicate_result:
                ai_result['duplicate_check'] = duplicate_result
                logger.info(f"🔍 Duplicate check completed for {filename}: {duplicate_result['has_duplicates']}")
            
            # Step 3.6: 🚀 FAZA 1 v1.46: Order-Invoice Matching with Sequential Thinking
            order_match_result = self._check_order_invoice_matching(ai_result, file_id)
            if order_match_result:
                ai_result['order_match'] = order_match_result
                logger.info(f"📋 Order matching completed for {filename}: {order_match_result['order_match_found']}")
            
            # Step 4: Save processing data
            if not self.cache_service.save_processing_data(file_id, ai_result, extracted_text):
                logger.error(f"Failed to save processing data for {file_id}")
                # Continue anyway - we can still move the file
            
            # Step 5: Create preview copy
            preview_path = self.cache_service.create_preview_copy(file_id, temp_path)
            
            # Step 6: Move file to processing folder (unless skip_move is True)
            if not skip_move:
                if not self.drive_service.move_file(file_id, self.folders['inbox'], self.folders['processing']):
                    logger.error(f"Failed to move file {file_id} to processing folder")
                    self.cache_service.cleanup_file(temp_path)
                    return False
            
            # Step 7: Cleanup temp download file
            self.cache_service.cleanup_file(temp_path)
            
            logger.info(f"✅ File {filename} processed successfully and ready for editing")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error processing file {file_id}: {e}")
            # Cleanup on error
            temp_path = self.cache_service.get_temp_file_path(file_id)
            self.cache_service.cleanup_file(temp_path)
            
            if not skip_move:
                self._move_to_errors(file_id, f"Processing error: {str(e)}")
            return False
    
    def _move_to_errors(self, file_id: str, error_message: str) -> bool:
        """
        Move file to errors folder and log the error
        
        Args:
            file_id: Google Drive file ID
            error_message: Error description
            
        Returns:
            True if moved successfully, False otherwise
        """
        try:
            success = self.drive_service.move_file(
                file_id, 
                self.folders['inbox'], 
                self.folders['errors']
            )
            
            if success:
                logger.error(f"📁 File {file_id} moved to errors folder: {error_message}")
            else:
                logger.error(f"❌ Failed to move file {file_id} to errors folder")
                
            return success
            
        except Exception as e:
            logger.error(f"❌ Error moving file {file_id} to errors: {e}")
            return False
    
    def _check_duplicates_during_processing(self, ai_result: Dict, file_id: str) -> Optional[Dict]:
        """
        Check for duplicates during dropzone processing
        
        Args:
            ai_result: AI analysis results
            file_id: Google Drive file ID
            
        Returns:
            Duplicate detection results or None
        """
        try:
            from services.duplicate_detection_service import get_duplicate_detection_service
            
            duplicate_service = get_duplicate_detection_service()
            
            # Use AI analysis results for duplicate checking
            invoice_data = {
                'kontrahent': ai_result.get('kontrahent', ''),
                'numer_faktury': ai_result.get('numer_faktury', ''),
                'kwota_brutto': ai_result.get('brutto', ai_result.get('kwota_brutto', 0)),
                'kwota_netto': ai_result.get('kwota_netto', 0),
                'nip': ai_result.get('nip', ''),
                'data_wystawienia': ai_result.get('data_wystawienia', ''),
                'typ': ai_result.get('typ', 'Faktura')
            }
            
            # Perform duplicate detection
            duplicate_result = duplicate_service.check_duplicates_unified(
                invoice_data=invoice_data,
                source='dropzone',
                check_proforma=True
            )
            
            return duplicate_result
            
        except Exception as e:
            logger.error(f"❌ Error checking duplicates during processing: {e}")
            return None
    
    def _check_order_invoice_matching(self, ai_result: Dict, file_id: str) -> Optional[Dict]:
        """
        Check for order-invoice matching using Sequential Thinking
        
        Args:
            ai_result: AI analysis results
            file_id: Google Drive file ID
            
        Returns:
            Order matching results or None
        """
        try:
            from services.order_management_service import get_order_management_service
            
            order_service = get_order_management_service()
            
            # Use AI analysis results for order matching
            invoice_data = {
                'kontrahent': ai_result.get('kontrahent', ''),
                'numer_faktury': ai_result.get('numer_faktury', ''),
                'kwota_brutto': ai_result.get('brutto', ai_result.get('kwota_brutto', 0)),
                'kwota_netto': ai_result.get('kwota_netto', 0),
                'nip': ai_result.get('nip', ''),
                'data_wystawienia': ai_result.get('data_wystawienia', ''),
                'typ': ai_result.get('typ', 'Faktura')
            }
            
            # Perform Sequential Thinking order-invoice matching
            order_match_result = order_service.sequential_invoice_order_matching(invoice_data)
            
            # Log results for visibility
            if order_match_result.get('order_match_found'):
                matched_order = order_match_result.get('matched_order', {})
                confidence = order_match_result.get('confidence_score', 0)
                logger.info(f"📋 Order match found: {matched_order.get('order_id', 'Unknown')} (confidence: {confidence:.2f})")
            else:
                reason = order_match_result.get('reason', 'No specific reason')
                logger.info(f"📭 No order match: {reason}")
            
            return order_match_result
            
        except Exception as e:
            logger.error(f"❌ Error in order-invoice matching: {e}")
            return None
    
    def _get_current_queue_size(self) -> int:
        """Get current number of files in processing queue"""
        return self.drive_service.count_files_in_folder(self.folders['processing'])
    
    def get_folder_stats(self) -> Dict[str, int]:
        """
        Get file counts for all workflow folders
        Uses caching for performance
        
        Returns:
            Dictionary mapping folder names to file counts
        """
        # Try to get from cache first
        cached_stats = self.cache_service.get_cached_stats(max_age_seconds=120)  # 2 minutes
        
        if cached_stats is not None:
            return cached_stats
            
        # Get fresh stats
        stats = self.drive_service.get_folder_stats(self.folders)
        
        # Cache the results
        self.cache_service.cache_folder_stats(stats)
        
        return stats
    
    def get_processing_files(self, page: int = 1, limit: int = 10) -> Dict[str, Any]:
        """
        Get paginated list of files ready for editing
        
        Args:
            page: Page number (1-based)
            limit: Files per page
            
        Returns:
            Dictionary with files and pagination info
        """
        try:
            # Calculate offset
            offset = (page - 1) * limit
            
            # 🚀 SERENA PRODUCTION FIX: Try Google Drive first, fallback to cache files
            try:
                # Get all files in processing folder
                all_files = self.drive_service.list_files_in_folder(
                    folder_id=self.folders['processing'],
                    fields="files(id,name,createdTime,modifiedTime)"
                )
                
                # Validate we have proper data structure
                if not all_files or not all(isinstance(f, dict) and 'id' in f for f in all_files):
                    raise ValueError("Invalid Drive API response")
                    
                # Sort by creation time (newest first)
                all_files.sort(key=lambda x: x.get('createdTime', ''), reverse=True)
                
            except Exception as drive_error:
                logger.warning(f"⚠️ Google Drive API failed: {drive_error}. Using cache fallback...")
                
                # 🆘 FALLBACK: Use cache files from /tmp/ but ONLY if they have status 'ready_for_edit'
                import glob
                import json
                import os
                from datetime import datetime
                
                all_files = []
                cache_pattern = "/tmp/dropzone_data_*.json"
                cache_files = glob.glob(cache_pattern)
                
                for cache_file in cache_files:
                    try:
                        # Extract file_id from cache filename
                        file_id = os.path.basename(cache_file).replace("dropzone_data_", "").replace(".json", "")
                        
                        # Load cache to get creation time if available
                        with open(cache_file, 'r', encoding='utf-8') as f:
                            cache_data = json.load(f)
                        
                        # 🔧 SERENA FIX: Only include files with status 'ready_for_edit' (processing folder)
                        file_status = cache_data.get('status', '')
                        if file_status != 'ready_for_edit':
                            logger.debug(f"📭 Skipping file {file_id} with status: {file_status}")
                            continue
                        
                        # Get file stats for timestamp
                        file_stat = os.stat(cache_file)
                        created_time = datetime.fromtimestamp(file_stat.st_mtime).isoformat() + 'Z'
                        
                        # Build filename from contractor name - preserve original extension
                        contractor_name = cache_data.get('ai_data', {}).get('kontrahent', 'Unknown')
                        # 🔧 FIX: Use original filename extension, not hardcoded .pdf
                        original_filename = cache_data.get('extracted_text', {}).get('filename', '')
                        original_ext = os.path.splitext(original_filename)[1] if original_filename else '.pdf'
                        filename = f"{contractor_name}{original_ext}"
                        
                        all_files.append({
                            'id': file_id,
                            'name': filename,
                            'createdTime': created_time,
                            'modifiedTime': created_time
                        })
                        
                    except Exception as cache_error:
                        logger.warning(f"⚠️ Error processing cache file {cache_file}: {cache_error}")
                        continue
                
                # Sort by modification time (newest first) 
                all_files.sort(key=lambda x: x.get('createdTime', ''), reverse=True)
                
                logger.info(f"📦 FALLBACK: Using {len(all_files)} files from cache")
            
            total = len(all_files)
            paginated_files = all_files[offset:offset + limit]
            
            # Enrich files with processing data
            enriched_files = []
            for file_info in paginated_files:
                processing_data = self.cache_service.load_processing_data(file_info['id'])
                
                if processing_data:
                    ai_data = processing_data.get('ai_data', {})
                    duplicate_check = ai_data.get('duplicate_check', {})
                    order_match = ai_data.get('order_match', {})
                    
                    # Determine status based on duplicates and order matching
                    status = '⏳ Oczekuje na edycję'
                    
                    # 🚀 FAZA 1 v1.46: Priorytet dla order matching 
                    if order_match.get('order_match_found'):
                        confidence = order_match.get('confidence_score', 0)
                        if confidence >= 0.9:
                            status = '📋 Dopasowano zamówienie'
                        elif confidence >= 0.7:
                            status = '📋 Prawdopodobne zamówienie'
                        else:
                            status = '📋 Możliwe zamówienie'
                    elif duplicate_check.get('has_duplicates'):
                        confidence = duplicate_check.get('confidence_score', 0)
                        if confidence >= 0.9:
                            status = '⚠️ Możliwy duplikat'
                        elif confidence >= 0.7:
                            status = '❓ Sprawdź duplikat'
                        else:
                            status = '⏳ Oczekuje na edycję'
                    
                    # 🔧 FIX: Preserve original extension instead of hardcoding .pdf
                    extracted_text_data = processing_data.get('extracted_text', {})
                    # Handle case where extracted_text might be a string instead of dict
                    if isinstance(extracted_text_data, str):
                        original_filename = ''
                    else:
                        original_filename = extracted_text_data.get('filename', '') if extracted_text_data else ''
                    original_ext = os.path.splitext(original_filename)[1] if original_filename else '.pdf'
                    
                    enriched_file = {
                        'id': file_info['id'],
                        'file_id': file_info['id'],  # Add file_id field for JavaScript compatibility
                        'name': file_info.get('name', f"Dokument_{file_info['id'][:8]}{original_ext}"),
                        'filename': file_info.get('name', f"Dokument_{file_info['id'][:8]}{original_ext}"),
                        'created': file_info.get('createdTime'),
                        'modified': file_info.get('modifiedTime'),
                        'status': status,
                        'status_display': status,
                        'kontrahent': ai_data.get('kontrahent', 'Nieznany'),
                        # 🚀 SERENA FIX: Dodaj numer_faktury dla frontendu
                        'numer_faktury': ai_data.get('numer_faktury', ai_data.get('numer', 'Brak')),
                        # 🚀 SERENA FIX: Dodaj ai_data dla kompatybilności z frontendem
                        'ai_data': {
                            'numer_faktury': ai_data.get('numer_faktury', ai_data.get('numer', 'Brak')),
                            'kontrahent': ai_data.get('kontrahent', 'Nieznany'),
                            'nip': ai_data.get('nip', ''),
                            'data_wystawienia': ai_data.get('data_wystawienia', '')
                        },
                        'kwota_brutto': ai_data.get('brutto', ai_data.get('kwota_brutto', 0.0)),
                        'can_edit': True,
                        'needs_processing': False,
                        'editor_url': f"/editor?source=dropzone&id=dropzone_{file_info['id']}",
                        'preview_path': f"/tmp/dropzone_{file_info['id']}{original_ext}",
                        'has_duplicates': duplicate_check.get('has_duplicates', False),
                        'duplicate_confidence': duplicate_check.get('confidence_score', 0.0),
                        'duplicate_count': len(duplicate_check.get('exact_matches', [])) + len(duplicate_check.get('fuzzy_matches', [])),
                        # 🚀 FAZA 1 v1.46: Order matching info
                        'has_order_match': order_match.get('order_match_found', False),
                        'order_match_confidence': order_match.get('confidence_score', 0.0),
                        'matched_order_id': order_match.get('matched_order', {}).get('order_id', ''),
                        'order_match_recommendation': order_match.get('recommendation', '')
                    }
                else:
                    # Check if file is currently being processed
                    # Files in processing folder but without cache data are likely being processed
                    current_time = self._get_current_time()
                    file_created = file_info.get('createdTime')
                    
                    # Determine status based on how long file has been in processing
                    is_recent = self._is_recent_file(file_created, minutes_threshold=30)
                    
                    if is_recent:
                        # File was recently added to processing - likely being processed
                        status = '🔄 Czytanie OCR...'
                        status_display = '🔄 Czytanie OCR...'
                    else:
                        # File has been in processing for a while without data - likely still processing
                        status = '🔄 Trwa przetwarzanie...'
                        status_display = '🔄 Trwa przetwarzanie...'
                    
                    # Fallback for files without processing data
                    # 🔧 FIX: Use .pdf as fallback for files without processing data
                    fallback_ext = '.pdf'
                    
                    enriched_file = {
                        'id': file_info['id'],
                        'file_id': file_info['id'],  # Add file_id field for JavaScript compatibility
                        'name': file_info.get('name', f"Dokument_{file_info['id'][:8]}{fallback_ext}"),
                        'filename': file_info.get('name', f"Dokument_{file_info['id'][:8]}{fallback_ext}"),
                        'created': file_info.get('createdTime'),
                        'modified': file_info.get('modifiedTime'),
                        'status': status,
                        'status_display': status_display,
                        'kontrahent': 'Nieznany',
                        # 🚀 SERENA FIX: Dodaj numer_faktury dla fallback
                        'numer_faktury': 'Brak',
                        # 🚀 SERENA FIX: Dodaj ai_data dla fallback
                        'ai_data': {
                            'numer_faktury': 'Brak',
                            'kontrahent': 'Nieznany'
                        },
                        'kwota_brutto': 0.0,
                        'can_edit': not is_recent,  # Don't allow editing during processing
                        'needs_processing': True,
                        'editor_url': f"/editor?source=dropzone&id=dropzone_{file_info['id']}",
                        'preview_path': f"/tmp/dropzone_{file_info['id']}{fallback_ext}"
                    }
                
                enriched_files.append(enriched_file)
            
            return {
                'success': True,
                'files': enriched_files,
                'pagination': {
                    'current_page': page,
                    'limit': limit,
                    'total_files': total,
                    'total_pages': (total + limit - 1) // limit if total > 0 else 0,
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
                },
                'error': str(e)
            }
    
    def get_service_health(self) -> Dict[str, Any]:
        """
        Check health of all services
        
        Returns:
            Dictionary with health status of all services
        """
        health_status = {
            'overall_healthy': True,
            'services': {}
        }
        
        # Check Drive service
        drive_healthy = self.drive_service.is_healthy()
        health_status['services']['drive'] = {
            'healthy': drive_healthy,
            'name': 'DriveService'
        }
        
        # Check other services (basic checks)
        health_status['services']['ocr'] = {
            'healthy': True,  # OCRService doesn't have external dependencies in basic form
            'name': 'OCRService'
        }
        
        health_status['services']['ai'] = {
            'healthy': True,  # AIService uses existing openai_service
            'name': 'AIService'
        }
        
        health_status['services']['cache'] = {
            'healthy': True,  # CacheService is file-based, always healthy
            'name': 'CacheService'
        }
        
        # Overall health
        health_status['overall_healthy'] = all(
            service['healthy'] for service in health_status['services'].values()
        )
        
        return health_status
    
    def _get_current_time(self) -> str:
        """Get current time in ISO format for comparison"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def _is_recent_file(self, file_created_time: str, minutes_threshold: int = 30) -> bool:
        """
        Check if file was created recently (within threshold)
        
        Args:
            file_created_time: ISO timestamp string from Google Drive
            minutes_threshold: How many minutes to consider as "recent"
            
        Returns:
            True if file is recent, False otherwise
        """
        if not file_created_time:
            return False
            
        try:
            from datetime import datetime, timedelta
            
            # Parse Google Drive timestamp (RFC 3339 format)
            if file_created_time.endswith('Z'):
                file_time = datetime.fromisoformat(file_created_time[:-1])
            else:
                file_time = datetime.fromisoformat(file_created_time.replace('Z', '+00:00'))
            
            # Get current time
            current_time = datetime.now()
            
            # Compare with threshold
            time_diff = current_time - file_time.replace(tzinfo=None)
            return time_diff.total_seconds() < (minutes_threshold * 60)
            
        except Exception as e:
            logger.warning(f"Error parsing timestamp {file_created_time}: {e}")
            # If we can't parse time, assume it's not recent to avoid false positives
            return False
    
    def get_workflow_stats(self) -> Dict[str, Any]:
        """
        Get comprehensive workflow statistics
        
        Returns:
            Dictionary with workflow statistics
        """
        return {
            'folder_stats': self.get_folder_stats(),
            'queue_status': {
                'current_size': self._get_current_queue_size(),
                'max_size': self.max_queue_size,
                'available_slots': self.max_queue_size - self._get_current_queue_size()
            },
            'cache_stats': self.cache_service.get_cache_stats(),
            'service_health': self.get_service_health()
        }
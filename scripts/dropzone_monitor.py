#!/usr/bin/env python3
"""
Dropzone Monitor - Monitoruje folder inbox i przetwarza nowe faktury
"""
import sys
import os
import json
import time
import logging
from datetime import datetime
from pathlib import Path

# Add app path for imports
sys.path.insert(0, '/opt/faktury-app')

from googleapiclient.discovery import build
from google.oauth2.service_account import Credentials
from processors.pdf_processor import extract_text_from_document
# Import invoice processing functions
import sys
sys.path.append('/opt/faktury-app')
from services.universal_parser import parse_document_universal

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/opt/faktury-app/logs/dropzone.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def load_dropzone_config():
    """Load dropzone folder configuration"""
    try:
        with open('/opt/faktury-app/dropzone_config.json', 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"❌ Cannot load dropzone config: {e}")
        return None

def initialize_drive_service():
    """Initialize Google Drive API service"""
    try:
        creds_path = '/opt/faktury-app/workspace-credentials.json'
        credentials = Credentials.from_service_account_file(creds_path)
        return build('drive', 'v3', credentials=credentials)
    except Exception as e:
        logger.error(f"❌ Drive service init failed: {e}")
        return None

def scan_inbox_folder(drive_service, inbox_folder_id):
    """Scan inbox folder for new PDF files"""
    try:
        query = f"'{inbox_folder_id}' in parents and mimeType='application/pdf'"
        
        result = drive_service.files().list(
            q=query,
            fields='files(id,name,createdTime,size)',
            orderBy="createdTime desc",
            supportsAllDrives=True,
            includeItemsFromAllDrives=True
        ).execute()
        
        files = result.get('files', [])
        logger.info(f"📥 Found {len(files)} files in inbox")
        
        return files
        
    except Exception as e:
        logger.error(f"❌ Inbox scan failed: {e}")
        return []

def download_file(drive_service, file_id, local_path):
    """Download file from Google Drive to local path"""
    try:
        request = drive_service.files().get_media(fileId=file_id)
        
        with open(local_path, 'wb') as f:
            downloader = request.execute()
            f.write(downloader)
        
        logger.info(f"📥 Downloaded: {local_path}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Download failed: {e}")
        return False

def move_file_to_folder(drive_service, file_id, target_folder_id, source_folder_id):
    """Move file from source to target folder"""
    try:
        # Remove from source and add to target
        drive_service.files().update(
            fileId=file_id,
            addParents=target_folder_id,
            removeParents=source_folder_id,
            fields='id,parents',
            supportsAllDrives=True
        ).execute()
        
        logger.info(f"📁 Moved file {file_id} to folder {target_folder_id}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Move failed: {e}")
        return False

def process_invoice_file(file_path, file_name):
    """Process downloaded invoice file using existing pipeline"""
    try:
        logger.info(f"🔍 Processing invoice: {file_name}")
        
        # 1. Extract text using existing PDF processor
        with open(file_path, 'rb') as f:
            result = extract_text_from_document(f, file_name)
        
        # Handle tuple return (text, metadata)
        if isinstance(result, tuple):
            text_content = result[0]
            metadata = result[1] if len(result) > 1 else {}
        else:
            text_content = result
            metadata = {}
            
        if not text_content:
            raise Exception("Could not extract text from PDF")
        
        # 2. Parse with Universal Parser
        parsed_data = parse_document_universal(text_content, file_name)
        if not parsed_data:
            raise Exception("Universal parser failed")
        
        # 3. Process with invoice processor (simplified for dropzone)
        # For dropzone, we'll create a simplified processing
        invoice_data = {
            'kontrahent': parsed_data.get('kontrahent', 'Unknown'),
            'kwota_brutto': parsed_data.get('kwota_brutto', 0),
            'kwota_netto': parsed_data.get('kwota_netto', 0),
            'vat': parsed_data.get('vat', 0),
            'numer_faktury': parsed_data.get('numer_faktury', ''),
            'data_wystawienia': parsed_data.get('data_wystawienia', ''),
            'przedmiot': parsed_data.get('przedmiot', ''),
            'nip': parsed_data.get('nip', ''),
            'confidence': parsed_data.get('confidence', 0.5)
        }
        
        logger.info(f"✅ Processed: {invoice_data.get('kontrahent', 'Unknown')} - {invoice_data.get('kwota_brutto', '0')} zł")
        
        return {
            'success': True,
            'data': invoice_data,
            'kontrahent': invoice_data.get('kontrahent', 'Unknown'),
            'kwota_brutto': invoice_data.get('kwota_brutto', 0),
            'numer_faktury': invoice_data.get('numer_faktury', ''),
            'processed_at': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Processing failed: {e}")
        return {
            'success': False,
            'error': str(e),
            'processed_at': datetime.now().isoformat()
        }

def save_processing_result(file_id, file_name, result):
    """Save processing result to queue file"""
    try:
        queue_file = '/opt/faktury-app/data/dropzone_queue.json'
        
        # Load existing queue
        queue = []
        if os.path.exists(queue_file):
            with open(queue_file, 'r') as f:
                queue = json.load(f)
        
        # Add new result
        queue_item = {
            'file_id': file_id,
            'file_name': file_name,
            'result': result,
            'status': 'processed' if result['success'] else 'error',
            'needs_review': True,
            'created_at': datetime.now().isoformat()
        }
        
        queue.append(queue_item)
        
        # Save updated queue
        with open(queue_file, 'w') as f:
            json.dump(queue, f, indent=2, ensure_ascii=False)
        
        logger.info(f"💾 Saved to queue: {file_name}")
        
    except Exception as e:
        logger.error(f"❌ Queue save failed: {e}")

def get_invoice_count_in_table():
    """Check how many invoices are currently in processing table"""
    try:
        import sqlite3
        conn = sqlite3.connect('/opt/faktury-app/data/fakturnik.db')
        cursor = conn.cursor()
        
        # Count invoices in processing state (not paid)
        cursor.execute("""
            SELECT COUNT(*) FROM faktury 
            WHERE deleted_at IS NULL
            AND (status_platnosci != 'Opłacona' OR status_platnosci IS NULL)
        """)
        
        count = cursor.fetchone()[0]
        conn.close()
        
        logger.info(f"📊 Current invoice count in table: {count}")
        return count
        
    except Exception as e:
        logger.error(f"❌ Error checking invoice count: {e}")
        return 999  # Return high number to prevent processing if error


def process_new_files():
    """Main processing function - scan and process new files"""
    logger.info("🚀 Starting dropzone monitor...")
    
    # Check if we have less than 7 invoices in table
    current_invoice_count = get_invoice_count_in_table()
    if current_invoice_count >= 7:
        logger.info(f"📋 Table already has {current_invoice_count} invoices (limit: 7). Skipping processing.")
        return
    
    logger.info(f"✅ Table has {current_invoice_count} invoices. Proceeding with processing.")
    
    # Load configuration
    config = load_dropzone_config()
    if not config:
        return
    
    # Initialize services
    drive_service = initialize_drive_service()
    if not drive_service:
        return
    
    # Scan inbox folder
    inbox_files = scan_inbox_folder(drive_service, config['INBOX_FOLDER_ID'])
    if not inbox_files:
        logger.info("📭 No files to process")
        return
    
    # Process each file
    temp_dir = '/opt/faktury-app/temp/dropzone'
    os.makedirs(temp_dir, exist_ok=True)
    
    for file_info in inbox_files:
        file_id = file_info['id']
        file_name = file_info['name']
        
        logger.info(f"📄 Processing: {file_name}")
        
        try:
            # Download file
            local_path = os.path.join(temp_dir, file_name)
            if not download_file(drive_service, file_id, local_path):
                continue
            
            # Process invoice
            result = process_invoice_file(local_path, file_name)
            
            # Save result to queue
            save_processing_result(file_id, file_name, result)
            
            # Move file to appropriate folder
            if result['success']:
                # Move to processing folder (waiting for user review)
                target_folder = config['PROCESSING_FOLDER_ID']
                logger.info(f"✅ Moving to processing folder")
            else:
                # Move to errors folder
                target_folder = config['ERRORS_FOLDER_ID']
                logger.info(f"❌ Moving to errors folder")
            
            move_file_to_folder(
                drive_service, 
                file_id, 
                target_folder, 
                config['INBOX_FOLDER_ID']
            )
            
            # Cleanup local file
            if os.path.exists(local_path):
                os.remove(local_path)
            
            logger.info(f"✅ Completed: {file_name}")
            
        except Exception as e:
            logger.error(f"❌ Failed to process {file_name}: {e}")
            
            # Move to errors folder on any exception
            try:
                move_file_to_folder(
                    drive_service,
                    file_id,
                    config['ERRORS_FOLDER_ID'],
                    config['INBOX_FOLDER_ID']
                )
            except:
                pass

if __name__ == "__main__":
    process_new_files()

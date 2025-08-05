#\!/usr/bin/env python3
"""
Reconstruct dropzone cache from existing temp files and processing folder
"""

import os
import json
import sys
from pathlib import Path

# Add the app directory to Python path
sys.path.insert(0, '/opt/faktury-app')

def reconstruct_cache():
    from services.google_drive import initialize_google_drive
    from config.settings import WORKFLOW_PROCESSING_FOLDER_ID, UPLOAD_FOLDER
    
    print("🔄 Reconstructing dropzone cache...")
    
    # Initialize Google Drive
    drive_service = initialize_google_drive()
    if not drive_service:
        print("❌ Failed to initialize Google Drive")
        return False
    
    # Get files from processing folder
    result = drive_service.files().list(
        q=f"'{WORKFLOW_PROCESSING_FOLDER_ID}' in parents and trashed=false",
        fields="files(id,name,createdTime,modifiedTime)",
        pageSize=50,
        supportsAllDrives=True,
        includeItemsFromAllDrives=True
    ).execute()
    
    files = result.get('files', [])
    print(f"📄 Found {len(files)} files in processing folder")
    
    # Look for corresponding temp files
    cache_data = {}
    temp_dir = Path("/tmp")
    
    for file in files:
        file_id = file['id']
        filename = file['name']
        
        # Look for temp file
        temp_pattern = f"dropzone_*{file_id}*.pdf"
        matching_files = list(temp_dir.glob(temp_pattern))
        
        if not matching_files:
            # Try different pattern
            temp_pattern = f"dropzone_{file_id[:8]}*.pdf"
            matching_files = list(temp_dir.glob(temp_pattern))
        
        if matching_files:
            temp_file = matching_files[0]
            print(f"✅ Found temp file for {filename}: {temp_file.name}")
            
            # Create basic cache entry
            cache_data[file_id] = {
                'invoice_data': {
                    'kontrahent': 'Wymagana edycja',
                    'kwota_brutto': 0,
                    'numer_faktury': '',
                    'data_faktury': '',
                    'data_dodania': '',
                    'przedmiot': 'Odzyskano z cache'
                },
                'preview_file': f"/tmp/{temp_file.name}",
                'processed_at': file.get('modifiedTime', ''),
                'status': 'ready'
            }
        else:
            print(f"⚠️ No temp file found for {filename}")
            # Create placeholder entry
            cache_data[file_id] = {
                'invoice_data': {
                    'kontrahent': 'Oczekuje na przetworzenie',
                    'kwota_brutto': 0,
                    'numer_faktury': '',
                    'data_faktury': '',
                    'data_dodania': '',
                    'przedmiot': ''
                },
                'preview_file': None,
                'processed_at': file.get('modifiedTime', ''),
                'status': 'pending'
            }
    
    # Save cache file
    cache_file = os.path.join(UPLOAD_FOLDER, 'dropzone_processed.json')
    os.makedirs(os.path.dirname(cache_file), exist_ok=True)
    
    with open(cache_file, 'w') as f:
        json.dump(cache_data, f, indent=2)
    
    print(f"💾 Saved cache with {len(cache_data)} entries to {cache_file}")
    return True

if __name__ == '__main__':
    if reconstruct_cache():
        print("✅ Cache reconstruction completed successfully")
    else:
        print("❌ Cache reconstruction failed")

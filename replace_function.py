#\!/usr/bin/env python3
import re

# Read the file
with open('blueprints/editor.py', 'r') as f:
    content = f.read()

# Create the new function
new_function = '''def get_processing_files():
    """Get list of files currently in processing folder waiting for editing - DB VERSION"""
    # Get pagination parameters
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))
    skip = (page - 1) * page_size
    try:
        from services.dropzone_manager import dropzone_manager
        from services.dropzone_db import dropzone_db
        from config.settings import WORKFLOW_PROCESSING_FOLDER_ID
        
        logger.info("📋 Getting list of files in processing folder (DB version)...")
        logger.info(f"🔍 WORKFLOW_PROCESSING_FOLDER_ID: {WORKFLOW_PROCESSING_FOLDER_ID}")
        
        # Get files from processing folder
        result = dropzone_manager.drive_service.files().list(
            q=f"'{WORKFLOW_PROCESSING_FOLDER_ID}' in parents and trashed=false",
            fields="files(id,name,createdTime,modifiedTime)",
            orderBy="modifiedTime desc",
            pageSize=page_size,
            supportsAllDrives=True,
            includeItemsFromAllDrives=True
        ).execute()
        
        files = result.get('files', [])
        logger.info(f"📄 Found {len(files)} files in processing folder")
        
        # Format files for display using database
        processing_files = []
        for file in files:
            file_id = file['id']
            filename = file['name']
            
            # Get file data from database
            db_record = dropzone_db.get_file(file_id)
            
            if db_record and db_record.get('status') in ['ready', 'completed']:
                # File has been processed
                invoice_data = db_record.get('invoice_data', {})
                
                # Create session ID for editor (consistent, based on file_id only)
                session_id = f"dropzone_{file_id[:8]}"
                
                # Store in session for editor access
                session[f'dropzone_data_{session_id}'] = {
                    'invoice_data': invoice_data,
                    'preview_file': db_record.get('preview_path'),
                    'original_filename': filename,
                    'processed_at': db_record.get('processed_at'),
                    'file_id': file_id
                }
                
                processing_files.append({
                    'file_id': file_id,
                    'filename': filename,
                    'kontrahent': invoice_data.get('kontrahent', 'Wymagana edycja'),
                    'kwota_brutto': invoice_data.get('kwota_brutto', 0),
                    'status': 'ready',
                    'editor_url': f'/editor?source=dropzone&id={session_id}',
                    'created_time': file.get('createdTime'),
                    'modified_time': file.get('modifiedTime')
                })
                
            else:
                # No data yet or processing failed - needs processing
                status = 'pending'
                if db_record and db_record.get('error_message'):
                    status = 'error'
                
                processing_files.append({
                    'file_id': file_id,
                    'filename': filename,
                    'kontrahent': 'Oczekuje na przetworzenie' if status == 'pending' else 'Błąd przetwarzania',
                    'kwota_brutto': 0,
                    'status': status,
                    'editor_url': None,
                    'created_time': file.get('createdTime'),
                    'modified_time': file.get('modifiedTime'),
                    'error_message': db_record.get('error_message') if db_record else None
                })
        
        logger.info(f"📊 Returning {len(processing_files)} processing files")
        
        return jsonify({
            'success': True,
            'files': processing_files,
            'total': len(processing_files),
            'page': page,
            'page_size': page_size
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting processing files: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e),
            'files': [],
            'total': 0
        }), 500'''

# Find the function and replace it - look for the complete function block
# Pattern to match from def get_processing_files(): to the next function or decorator
pattern = r'def get_processing_files\(\):.*?(?=\n@editor_bp\.route|\ndef [a-zA-Z_]|\n\n@[a-zA-Z_]|\Z)'
new_content = re.sub(pattern, new_function, content, flags=re.DOTALL)

# Write back to file
with open('blueprints/editor.py', 'w') as f:
    f.write(new_content)

print('Function replaced successfully')

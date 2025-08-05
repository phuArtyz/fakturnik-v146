#!/usr/bin/env python3
# 🔄 AUTO DROPZONE - Automatyczne przetwarzanie co 5 minut
# Używane przez cron job: */5 * * * * /opt/faktury-app/scripts/auto_dropzone.py

import os
import sys
import logging
from datetime import datetime

# Dodaj ścieżkę do aplikacji
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/opt/faktury-app/logs/auto_dropzone.log'),
        logging.StreamHandler()  # Also log to stdout for cron debugging
    ]
)

logger = logging.getLogger(__name__)

def main():
    """Main function - automatyczne sprawdzanie dropzone"""
    try:
        logger.info("🔄 AUTO DROPZONE START - Checking for new files...")
        
        # Import services (po dodaniu ścieżki)
        from services.dropzone_manager import check_and_process_new_files
        
        # Sprawdź i przetworz nowe pliki (nie przenoszenia - pozostają w processing)
        result = check_and_process_new_files(skip_move=False)
        
        if result.get('success'):
            processed_count = result.get('processed_count', 0)
            success_count = result.get('success_count', 0)
            
            if processed_count > 0:
                logger.info(f"✅ Processed {processed_count} files, {success_count} successful")
                
                # Log szczegóły każdego pliku
                for file_result in result.get('files', []):
                    filename = file_result.get('filename', 'unknown')
                    success = file_result.get('success', False)
                    message = file_result.get('message', '')
                    
                    if success:
                        logger.info(f"  ✅ {filename}: {message}")
                    else:
                        logger.error(f"  ❌ {filename}: {message}")
            else:
                logger.info("📭 No new files to process")
        else:
            error_msg = result.get('message', 'Unknown error')
            logger.error(f"❌ Auto dropzone failed: {error_msg}")
            
    except Exception as e:
        logger.error(f"❌ Critical error in auto dropzone: {e}")
        import traceback
        logger.error(f"🔍 Traceback:\n{traceback.format_exc()}")
        sys.exit(1)
    
    logger.info("🔄 AUTO DROPZONE END")

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
# 🔄 AUTO DROPZONE V2 - Automatyczne przetwarzanie co 15 minut
# Uruchamia się tylko gdy w tabeli < 7 faktur
# Używane przez cron job: */15 * * * * /path/to/scripts/auto_dropzone.py

import os
import sys
import logging
import sqlite3
from datetime import datetime

# Dodaj ścieżkę do aplikacji
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('./logs/auto_dropzone_v2.log'),
        logging.StreamHandler()  # Also log to stdout for cron debugging
    ]
)

logger = logging.getLogger(__name__)

def get_invoice_count():
    """Sprawdź liczbę faktur w bazie danych"""
    try:
        db_path = './data/fakturnik.db'
        if not os.path.exists(db_path):
            logger.warning(f"⚠️ Database not found: {db_path}")
            return 0
            
        conn = sqlite3.connect(db_path)
        cursor = conn.execute("SELECT COUNT(*) FROM faktury WHERE deleted_at IS NULL")
        count = cursor.fetchone()[0]
        conn.close()
        
        logger.info(f"📊 Current invoice count: {count}")
        return count
        
    except Exception as e:
        logger.error(f"❌ Error checking invoice count: {e}")
        return 0

def main():
    """Main function - automatyczne sprawdzanie dropzone"""
    try:
        logger.info("🔄 AUTO DROPZONE V2 START - Checking conditions...")
        
        # 🔄 ZMIANA LOGIKI: Sprawdź czy są pliki do przetwarzania (bez limitu 7 faktur)
        # System ma 7 dni na przetworzenie, nie limit < 7 faktur w bazie
        logger.info("✅ Auto dropzone runs without invoice count limits - processing available files...")
        
        # Import V2 services
        from services.dropzone_manager_v2 import get_dropzone_manager_v2
        
        # Użyj V2 manager
        manager = get_dropzone_manager_v2()
        result = manager.check_and_process_new_files(skip_move=False)
        
        if result.get('success'):
            processed_count = result.get('processed_count', 0)
            success_count = result.get('success_count', 0)
            
            if processed_count > 0:
                logger.info(f"✅ V2: Processed {processed_count} files, {success_count} successful")
                
                # Log szczegóły każdego pliku (jeśli dostępne)
                files_data = result.get('files', [])
                if files_data:
                    for file_result in files_data:
                        filename = file_result.get('filename', 'unknown')
                        success = file_result.get('success', False)
                        message = file_result.get('message', '')
                        
                        if success:
                            logger.info(f"  ✅ {filename}: {message}")
                        else:
                            logger.error(f"  ❌ {filename}: {message}")
                else:
                    # V2 może zwracać inne format danych
                    logger.info(f"  📄 Files processed via V2 workflow service")
            else:
                logger.info("📭 No new files to process")
        else:
            error_msg = result.get('error', 'Unknown error')
            logger.error(f"❌ Auto dropzone V2 failed: {error_msg}")
            
    except Exception as e:
        logger.error(f"❌ Critical error in auto dropzone V2: {e}")
        import traceback
        logger.error(f"🔍 Traceback:\n{traceback.format_exc()}")
        sys.exit(1)
    
    logger.info("🔄 AUTO DROPZONE V2 END")

if __name__ == "__main__":
    main()
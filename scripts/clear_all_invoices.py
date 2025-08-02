#!/usr/bin/env python3
"""
Czyści wszystkie dane z tabeli faktury (włącznie z koszem)
"""

import sqlite3
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """Clear all invoices from database"""
    logger.info("🧹 Rozpoczynam czyszczenie tabeli faktury...")
    
    conn = sqlite3.connect('data/fakturnik.db')
    cursor = conn.cursor()
    
    try:
        # Start transaction
        conn.execute('BEGIN TRANSACTION')
        
        # Count current records
        cursor.execute("SELECT COUNT(*) FROM faktury")
        total_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM faktury WHERE deleted_at IS NULL")
        active_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM faktury WHERE deleted_at IS NOT NULL")
        trash_count = cursor.fetchone()[0]
        
        logger.info(f"📊 Stan przed czyszczeniem:")
        logger.info(f"   - Aktywne faktury: {active_count}")
        logger.info(f"   - W koszu: {trash_count}")
        logger.info(f"   - RAZEM: {total_count}")
        
        # Create backup first
        backup_time = datetime.now().strftime('%Y%m%d_%H%M%S')
        logger.info(f"💾 Tworzę kopię zapasową: faktury_backup_{backup_time}")
        cursor.execute(f"CREATE TABLE faktury_backup_{backup_time} AS SELECT * FROM faktury")
        
        # Delete ALL records
        logger.info("🗑️ Usuwam WSZYSTKIE rekordy z tabeli faktury...")
        cursor.execute("DELETE FROM faktury")
        deleted_count = cursor.rowcount
        
        # Reset autoincrement
        cursor.execute("DELETE FROM sqlite_sequence WHERE name='faktury'")
        
        # Commit transaction
        conn.commit()
        
        # Verify
        cursor.execute("SELECT COUNT(*) FROM faktury")
        final_count = cursor.fetchone()[0]
        
        logger.info("=" * 50)
        logger.info("✅ CZYSZCZENIE ZAKOŃCZONE!")
        logger.info(f"🗑️ Usunięto: {deleted_count} rekordów")
        logger.info(f"📋 Pozostało: {final_count} rekordów")
        logger.info(f"💾 Kopia zapasowa: faktury_backup_{backup_time}")
        logger.info("=" * 50)
        
    except Exception as e:
        logger.error(f"❌ BŁĄD: {e}")
        conn.rollback()
        raise
        
    finally:
        conn.close()

if __name__ == "__main__":
    main()
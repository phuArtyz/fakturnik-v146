#!/usr/bin/env python3
"""
Migration: Add soft delete support to faktury table
Adds deleted_at and deleted_by columns
"""

from services.database_service import get_database_service
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def migrate_add_soft_delete():
    """Add soft delete columns to faktury table"""
    db = get_database_service()
    
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if columns already exist
            cursor.execute("PRAGMA table_info(faktury)")
            columns = cursor.fetchall()
            column_names = [col[1] for col in columns]
            
            if 'deleted_at' in column_names:
                logger.info("✅ Kolumna deleted_at już istnieje")
            else:
                logger.info("➕ Dodawanie kolumny deleted_at...")
                cursor.execute("""
                    ALTER TABLE faktury 
                    ADD COLUMN deleted_at TIMESTAMP NULL
                """)
                logger.info("✅ Dodano deleted_at")
            
            if 'deleted_by' in column_names:
                logger.info("✅ Kolumna deleted_by już istnieje")
            else:
                logger.info("➕ Dodawanie kolumny deleted_by...")
                cursor.execute("""
                    ALTER TABLE faktury 
                    ADD COLUMN deleted_by VARCHAR(100) NULL
                """)
                logger.info("✅ Dodano deleted_by")
            
            # Create index for better performance
            try:
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_faktury_deleted_at 
                    ON faktury(deleted_at)
                """)
                logger.info("✅ Dodano index na deleted_at")
            except Exception as e:
                logger.warning(f"⚠️ Nie udało się dodać indexu: {e}")
            
            conn.commit()
            logger.info("🎉 Migracja zakończona pomyślnie!")
            
    except Exception as e:
        logger.error(f"❌ Błąd migracji: {e}")
        raise

if __name__ == '__main__':
    migrate_add_soft_delete()
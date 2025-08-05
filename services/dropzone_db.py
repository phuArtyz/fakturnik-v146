#\!/usr/bin/env python3
"""
Database service for dropzone file tracking
"""

import sqlite3
import json
import os
from datetime import datetime
from typing import Optional, List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class DropzoneDB:
    def __init__(self, db_path: str = "data/dropzone_tracking.db"):
        self.db_path = db_path
        self._ensure_db_exists()
    
    def _ensure_db_exists(self):
        """Ensure database and table exist"""
        if not os.path.exists(self.db_path):
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS dropzone_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_id TEXT UNIQUE NOT NULL,
                filename TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                preview_path TEXT,
                invoice_data TEXT,  -- JSON string
                error_message TEXT,
                processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_file_id ON dropzone_files(file_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_status ON dropzone_files(status)')
        
        conn.commit()
        conn.close()
    
    def add_file(self, file_id: str, filename: str, status: str = 'pending') -> bool:
        """Add new file to tracking"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO dropzone_files 
                (file_id, filename, status, updated_at)
                VALUES (?, ?, ?, ?)
            ''', (file_id, filename, status, datetime.now()))
            
            conn.commit()
            conn.close()
            logger.info(f"📝 Added file to tracking: {filename} ({file_id})")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to add file to tracking: {e}")
            return False
    
    def update_file(self, file_id: str, status: str = None, preview_path: str = None, 
                   invoice_data: Dict = None, error_message: str = None) -> bool:
        """Update file tracking information"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            updates = []
            params = []
            
            if status is not None:
                updates.append("status = ?")
                params.append(status)
            
            if preview_path is not None:
                updates.append("preview_path = ?")  
                params.append(preview_path)
            
            if invoice_data is not None:
                updates.append("invoice_data = ?")
                params.append(json.dumps(invoice_data))
            
            if error_message is not None:
                updates.append("error_message = ?")
                params.append(error_message)
            
            if updates:
                updates.append("updated_at = ?")
                params.append(datetime.now())
                params.append(file_id)
                
                query = f"UPDATE dropzone_files SET {', '.join(updates)} WHERE file_id = ?"
                cursor.execute(query, params)
                
                conn.commit()
                conn.close()
                logger.info(f"✅ Updated file tracking: {file_id}")
                return True
            
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to update file tracking: {e}")
            return False
    
    def get_file(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Get file tracking information"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM dropzone_files WHERE file_id = ?
            ''', (file_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                result = dict(row)
                if result['invoice_data']:
                    result['invoice_data'] = json.loads(result['invoice_data'])
                return result
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Failed to get file tracking: {e}")
            return None
    
    def get_files_by_status(self, status: str) -> List[Dict[str, Any]]:
        """Get all files with specific status"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM dropzone_files WHERE status = ?
                ORDER BY updated_at DESC
            ''', (status,))
            
            rows = cursor.fetchall()
            conn.close()
            
            results = []
            for row in rows:
                result = dict(row)
                if result['invoice_data']:
                    result['invoice_data'] = json.loads(result['invoice_data'])
                results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Failed to get files by status: {e}")
            return []
    
    def remove_file(self, file_id: str) -> bool:
        """Remove file from tracking"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('DELETE FROM dropzone_files WHERE file_id = ?', (file_id,))
            
            conn.commit()
            conn.close()
            logger.info(f"🗑️ Removed file from tracking: {file_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to remove file from tracking: {e}")
            return False
    
    def get_stats(self) -> Dict[str, int]:
        """Get status statistics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT status, COUNT(*) as count 
                FROM dropzone_files 
                GROUP BY status
            ''')
            
            rows = cursor.fetchall()
            conn.close()
            
            stats = {}
            for status, count in rows:
                stats[status] = count
            
            return stats
            
        except Exception as e:
            logger.error(f"❌ Failed to get stats: {e}")
            return {}

# Singleton instance
dropzone_db = DropzoneDB()

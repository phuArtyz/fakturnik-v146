#\!/usr/bin/env python3
"""
Create database table for dropzone file tracking
"""

import sqlite3
import os
import sys
from pathlib import Path

# Add the app directory to Python path  
sys.path.insert(0, '/opt/faktury-app')

def create_dropzone_table():
    # Set data directory directly
    
    db_path = 'data/dropzone_tracking.db'
    
    print(f"🗄️ Creating dropzone database at {db_path}")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create table for tracking dropzone files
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
    
    # Create index for faster lookups
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_file_id ON dropzone_files(file_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_status ON dropzone_files(status)')
    
    conn.commit()
    conn.close()
    
    print(f"✅ Database table created successfully")
    return True

if __name__ == '__main__':
    if create_dropzone_table():
        print("✅ Dropzone database setup completed")
    else:
        print("❌ Dropzone database setup failed")

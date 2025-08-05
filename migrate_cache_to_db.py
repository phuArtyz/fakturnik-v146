#\!/usr/bin/env python3
"""
Migrate existing JSON cache to database
"""

import os
import json
import sys
from pathlib import Path

# Add the app directory to Python path
sys.path.insert(0, '/opt/faktury-app')

def migrate_cache_to_db():
    from services.dropzone_db import dropzone_db
    
    print("🔄 Migrating cache to database...")
    
    cache_file = 'uploads/dropzone_processed.json'
    
    if not os.path.exists(cache_file):
        print(f"⚠️ Cache file not found: {cache_file}")
        return False
    
    try:
        with open(cache_file, 'r') as f:
            cache_data = json.load(f)
        
        print(f"📄 Found {len(cache_data)} entries in cache")
        
        migrated = 0
        for file_id, file_data in cache_data.items():
            # Extract basic info
            filename = file_data.get('filename', f'unknown_{file_id[:8]}.pdf')
            status = file_data.get('status', 'ready')
            preview_path = file_data.get('preview_file')
            invoice_data = file_data.get('invoice_data', {})
            
            # Add to database
            if dropzone_db.add_file(file_id, filename, status):
                if dropzone_db.update_file(
                    file_id=file_id,
                    preview_path=preview_path,
                    invoice_data=invoice_data
                ):
                    migrated += 1
        
        print(f"✅ Successfully migrated {migrated}/{len(cache_data)} entries")
        
        # Show stats
        stats = dropzone_db.get_stats()
        print(f"📊 Database stats: {stats}")
        
        return True
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        return False

if __name__ == '__main__':
    if migrate_cache_to_db():
        print("✅ Migration completed successfully")
    else:
        print("❌ Migration failed")

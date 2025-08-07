#\!/usr/bin/env python3
# Clean old dropzone preview files (7 days)

import os
import time
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def cleanup_old_previews():
    Remove preview files older than 7 days
    preview_dir = Path('/opt/faktury-app/uploads/dropzone_previews')
    if not preview_dir.exists():
        return
    
    cutoff_time = time.time() - (7 * 24 * 60 * 60)  # 7 days
    removed_count = 0
    
    for preview_file in preview_dir.glob('dropzone_*.pdf'):
        try:
            if preview_file.stat().st_mtime < cutoff_time:
                preview_file.unlink()
                removed_count += 1
                logger.info(f'🗑️ Removed old preview: {preview_file.name}')
        except Exception as e:
            logger.error(f'❌ Error removing {preview_file.name}: {e}')
    
    logger.info(f'🧹 Cleanup completed: {removed_count} files removed')

if __name__ == '__main__':
    cleanup_old_previews()

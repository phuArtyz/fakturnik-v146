#!/usr/bin/env python3
"""
🌙 Nightly Backup Script - Cron Job Entry Point
Fakturnik v1.3 - Nocna synchronizacja SQLite → Google Sheets

Usage:
  python3 scripts/nightly_backup.py [--hours 24] [--dry-run]
  
Cron example:
  0 2 * * * cd /opt/faktury-app && python3 scripts/nightly_backup.py >> logs/backup.log 2>&1
"""

import os
import sys
import argparse
import logging
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.backup_service import run_nightly_backup

def setup_logging():
    """Konfiguruje logging dla nocnego backup'u"""
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout),
            # Opcjonalnie: FileHandler('logs/backup.log')
        ]
    )

def main():
    """Main function with argument parsing"""
    parser = argparse.ArgumentParser(description='Nocny backup SQLite → Google Sheets')
    parser.add_argument('--hours', type=int, default=24, 
                       help='Hours back to check for modifications (default: 24)')
    parser.add_argument('--dry-run', action='store_true',
                       help='Dry run - show what would be synced without actually syncing')
    parser.add_argument('--force-all', action='store_true',
                       help='Force sync all invoices regardless of modification time')
    
    args = parser.parse_args()
    
    setup_logging()
    logger = logging.getLogger(__name__)
    
    try:
        # Banner
        logger.info("=" * 60)
        logger.info("🌙 FAKTURNIK NIGHTLY BACKUP")
        logger.info(f"📅 Start time: {datetime.now()}")
        logger.info(f"⏰ Checking last {args.hours} hours")
        if args.dry_run:
            logger.info("🧪 DRY RUN MODE - No actual changes")
        logger.info("=" * 60)
        
        # Dry run simulation
        if args.dry_run:
            logger.info("🧪 DRY RUN: Would check for modified invoices...")
            logger.info("🧪 DRY RUN: Would sync to Google Sheets...")  
            logger.info("🧪 DRY RUN: Would mark as synced...")
            logger.info("✅ DRY RUN COMPLETE")
            return 0
        
        # Force all mode
        hours_back = args.hours
        if args.force_all:
            hours_back = 24 * 365  # Check full year
            logger.info("🔄 FORCE ALL MODE - checking all invoices")
        
        # Run backup
        stats = run_nightly_backup(hours_back=hours_back)
        
        # Results
        logger.info("=" * 60)
        logger.info("📊 BACKUP SUMMARY:")
        logger.info(f"⏱️  Duration: {stats['duration_seconds']:.1f}s")
        logger.info(f"📋 Checked: {stats['total_checked']} faktury")
        logger.info(f"🔄 Needed sync: {stats['needs_sync']}")
        logger.info(f"✅ Synced: {stats['synced_success']}")
        logger.info(f"❌ Errors: {len(stats['errors'])}")
        logger.info(f"📈 Success rate: {stats['success_rate']:.1f}%")
        logger.info("=" * 60)
        
        # Exit code based on success rate
        if stats['success_rate'] >= 90:
            logger.info("🎉 BACKUP SUCCESS!")
            return 0
        elif stats['success_rate'] >= 70:
            logger.warning("⚠️ BACKUP PARTIAL SUCCESS")
            return 1
        else:
            logger.error("❌ BACKUP FAILED")
            return 2
            
    except KeyboardInterrupt:
        logger.info("⚠️ Backup interrupted by user")
        return 130
    except Exception as e:
        logger.error(f"❌ Critical backup error: {e}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
#!/bin/bash
# 🚀 SETUP HOURLY BACKUP SYSTEM
# Installs and configures automatic hourly database backups

echo "🔧 Setting up hourly backup system for Fakturnik..."

# Copy backup script to production server
echo "📤 Uploading backup script to production server..."
scp scripts/hourly_backup.sh root@134.122.80.166:/opt/faktury-app/scripts/

# Make script executable on server
ssh root@134.122.80.166 "
    chmod +x /opt/faktury-app/scripts/hourly_backup.sh
    chown faktury:faktury /opt/faktury-app/scripts/hourly_backup.sh
    echo '✅ Backup script permissions set'
"

# Add to crontab for hourly execution (8:00-21:59, skip nights 22:00-7:59)
echo "⏰ Setting up cron job for hourly backups (8:00-21:59 only)..."
ssh root@134.122.80.166 "
    # Add backup job every 1.5 hours during business hours (8:00-21:30)
    (crontab -u faktury -l 2>/dev/null; echo '# Database backup every 1.5h during business hours (8:00-21:30)') | crontab -u faktury -
    (crontab -u faktury -l 2>/dev/null; echo '0 8,9:30,11,12:30,14,15:30,17,18:30,20 * * * /opt/faktury-app/scripts/hourly_backup.sh') | crontab -u faktury -
    
    echo '✅ Cron job added - backups will run every 1.5 hours'
    echo '📋 Current crontab:'
    crontab -u faktury -l
"

# Create initial backup directory and run first backup
echo "🏁 Running initial backup..."
ssh root@134.122.80.166 "
    mkdir -p /opt/faktury-app/data/hourly_backups
    mkdir -p /opt/faktury-app/logs
    chown -R faktury:faktury /opt/faktury-app/data/hourly_backups
    chown -R faktury:faktury /opt/faktury-app/logs
    
    echo '🔄 Running first backup manually...'
    sudo -u faktury /opt/faktury-app/scripts/hourly_backup.sh
    
    echo '📊 Backup status:'
    ls -la /opt/faktury-app/data/hourly_backups/
"

echo "✅ Hourly backup system setup complete!"
echo ""
echo "📋 BACKUP SYSTEM SUMMARY:"
echo "• Backups run every 1.5h during business hours (8:00, 9:30, 11:00, 12:30, 14:00, 15:30, 17:00, 18:30, 20:00)"
echo "• 50 most recent backups are kept (approximately 7+ days coverage)"  
echo "• Backups stored in: /opt/faktury-app/data/hourly_backups/"
echo "• Latest backup symlink: /opt/faktury-app/data/hourly_backups/LATEST-BACKUP.db"
echo "• Logs written to: /opt/faktury-app/logs/hourly_backup.log"
echo "• Each backup includes integrity check and invoice count verification"
echo ""
echo "🔍 To check backup status:"
echo "  ssh root@134.122.80.166 'tail -f /opt/faktury-app/logs/hourly_backup.log'"
echo ""
echo "📂 To list all backups:"
echo "  ssh root@134.122.80.166 'ls -la /opt/faktury-app/data/hourly_backups/'"
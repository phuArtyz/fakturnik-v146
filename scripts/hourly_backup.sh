#!/bin/bash
# 🔄 HOURLY DATABASE BACKUP SYSTEM
# Fakturnik v1.46 - Automatyczne backupy co godzinę
# Keeps 50 most recent backups (48h + 2 extra)

BACKUP_DIR="/opt/faktury-app/data/hourly_backups"
DB_FILE="/opt/faktury-app/data/fakturnik.db"
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
BACKUP_NAME="hourly-backup-${TIMESTAMP}.db"
BACKUP_PATH="${BACKUP_DIR}/${BACKUP_NAME}"
LOGFILE="/opt/faktury-app/logs/hourly_backup.log"

# Create backup directory if it doesn't exist
mkdir -p "$BACKUP_DIR"
mkdir -p "/opt/faktury-app/logs"

# Function to log with timestamp
log_message() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOGFILE"
}

log_message "🔄 Starting hourly backup process..."

# Check if database exists and is accessible
if [ ! -f "$DB_FILE" ]; then
    log_message "❌ ERROR: Database file not found: $DB_FILE"
    exit 1
fi

# Check database integrity before backup
log_message "🔍 Checking database integrity..."
if ! sqlite3 "$DB_FILE" "PRAGMA integrity_check;" | grep -q "ok"; then
    log_message "❌ ERROR: Database integrity check failed!"
    exit 1
fi

# Create backup
log_message "💾 Creating backup: $BACKUP_NAME"
if cp "$DB_FILE" "$BACKUP_PATH"; then
    log_message "✅ Backup created successfully: $BACKUP_PATH"
    
    # Verify backup integrity
    if sqlite3 "$BACKUP_PATH" "PRAGMA integrity_check;" | grep -q "ok"; then
        log_message "✅ Backup integrity verified"
        
        # Get invoice count for verification
        INVOICE_COUNT=$(sqlite3 "$BACKUP_PATH" "SELECT COUNT(*) FROM faktury;" 2>/dev/null || echo "ERROR")
        PAID_COUNT=$(sqlite3 "$BACKUP_PATH" "SELECT COUNT(*) FROM faktury WHERE status_platnosci = 'Opłacona';" 2>/dev/null || echo "ERROR")
        
        log_message "📊 Backup stats: $INVOICE_COUNT total invoices, $PAID_COUNT paid"
        
        # Set proper permissions
        chmod 640 "$BACKUP_PATH"
        chown faktury:faktury "$BACKUP_PATH" 2>/dev/null || true
        
    else
        log_message "❌ ERROR: Backup integrity check failed, removing corrupted backup"
        rm -f "$BACKUP_PATH"
        exit 1
    fi
else
    log_message "❌ ERROR: Failed to create backup"
    exit 1
fi

# Clean up old backups - keep only 50 most recent
log_message "🧹 Cleaning up old backups..."
cd "$BACKUP_DIR" || exit 1

# Count current backups
BACKUP_COUNT=$(ls -1 hourly-backup-*.db 2>/dev/null | wc -l)
log_message "📁 Current backup count: $BACKUP_COUNT"

if [ "$BACKUP_COUNT" -gt 50 ]; then
    # Calculate how many to delete
    DELETE_COUNT=$((BACKUP_COUNT - 50))
    log_message "🗑️  Deleting $DELETE_COUNT old backups to maintain limit of 50"
    
    # Delete oldest backups
    ls -1t hourly-backup-*.db | tail -n "$DELETE_COUNT" | while read -r old_backup; do
        if [ -f "$old_backup" ]; then
            rm -f "$old_backup"
            log_message "🗑️  Deleted old backup: $old_backup"
        fi
    done
    
    # Verify count after cleanup
    NEW_COUNT=$(ls -1 hourly-backup-*.db 2>/dev/null | wc -l)
    log_message "📁 Backup count after cleanup: $NEW_COUNT"
fi

# Calculate disk usage
BACKUP_SIZE=$(du -sh "$BACKUP_DIR" 2>/dev/null | cut -f1)
log_message "💽 Total backup directory size: $BACKUP_SIZE"

# Create symlink to latest backup for easy access
LATEST_LINK="${BACKUP_DIR}/LATEST-BACKUP.db"
ln -sf "$BACKUP_NAME" "$LATEST_LINK"
log_message "🔗 Updated latest backup symlink: $LATEST_LINK"

log_message "✅ Hourly backup process completed successfully"
log_message "─────────────────────────────────────────────"

# Optional: Send status to monitoring system
# curl -s "http://localhost:5000/api/backup-status" -X POST -d '{"status":"success","backup":"'$BACKUP_NAME'"}' -H "Content-Type: application/json" >/dev/null 2>&1 || true
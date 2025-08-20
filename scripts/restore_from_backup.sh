#!/bin/bash
# 🔄 RESTORE DATABASE FROM HOURLY BACKUP
# Quick recovery tool for Fakturnik database

BACKUP_DIR="/opt/faktury-app/data/hourly_backups"
DB_FILE="/opt/faktury-app/data/fakturnik.db"
LOGFILE="/opt/faktury-app/logs/restore_backup.log"

# Function to log with timestamp
log_message() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOGFILE"
}

# Function to show usage
show_usage() {
    echo "🔄 RESTORE DATABASE FROM HOURLY BACKUP"
    echo ""
    echo "Usage:"
    echo "  $0                    # Show available backups"
    echo "  $0 <backup-name>      # Restore specific backup"
    echo "  $0 latest             # Restore latest backup"
    echo ""
    echo "Examples:"
    echo "  $0                    # List all backups"
    echo "  $0 latest             # Restore most recent backup"
    echo "  $0 hourly-backup-20250820-140002.db"
    echo ""
}

# Check if backup directory exists
if [ ! -d "$BACKUP_DIR" ]; then
    log_message "❌ ERROR: Backup directory not found: $BACKUP_DIR"
    echo "Run setup_hourly_backups.sh first!"
    exit 1
fi

# If no parameters, show available backups
if [ $# -eq 0 ]; then
    echo "📂 Available hourly backups:"
    echo ""
    cd "$BACKUP_DIR" || exit 1
    
    if ls hourly-backup-*.db >/dev/null 2>&1; then
        ls -lt hourly-backup-*.db | while read -r line; do
            filename=$(echo "$line" | awk '{print $9}')
            size=$(echo "$line" | awk '{print $5}')
            date=$(echo "$line" | awk '{print $6, $7, $8}')
            
            # Get backup stats
            invoice_count=$(sqlite3 "$filename" "SELECT COUNT(*) FROM faktury;" 2>/dev/null || echo "?")
            paid_count=$(sqlite3 "$filename" "SELECT COUNT(*) FROM faktury WHERE status_platnosci = 'Opłacona';" 2>/dev/null || echo "?")
            
            printf "  %-35s %8s  %s  📊 %s invoices (%s paid)\n" "$filename" "$size" "$date" "$invoice_count" "$paid_count"
        done
        
        echo ""
        echo "🔗 Latest backup symlink:"
        if [ -L "LATEST-BACKUP.db" ]; then
            latest_target=$(readlink LATEST-BACKUP.db)
            echo "  LATEST-BACKUP.db -> $latest_target"
        else
            echo "  (no latest symlink found)"
        fi
    else
        echo "  No backups found."
    fi
    
    echo ""
    show_usage
    exit 0
fi

# Get backup to restore
BACKUP_NAME="$1"

if [ "$BACKUP_NAME" = "latest" ]; then
    if [ -L "$BACKUP_DIR/LATEST-BACKUP.db" ]; then
        BACKUP_NAME=$(readlink "$BACKUP_DIR/LATEST-BACKUP.db")
        BACKUP_PATH="$BACKUP_DIR/$BACKUP_NAME"
        log_message "🔗 Using latest backup: $BACKUP_NAME"
    else
        log_message "❌ ERROR: Latest backup symlink not found"
        exit 1
    fi
else
    BACKUP_PATH="$BACKUP_DIR/$BACKUP_NAME"
fi

# Check if backup exists
if [ ! -f "$BACKUP_PATH" ]; then
    log_message "❌ ERROR: Backup not found: $BACKUP_PATH"
    echo ""
    echo "Available backups:"
    ls -1 "$BACKUP_DIR"/hourly-backup-*.db 2>/dev/null || echo "  (no backups found)"
    exit 1
fi

# Verify backup integrity
log_message "🔍 Verifying backup integrity: $BACKUP_NAME"
if ! sqlite3 "$BACKUP_PATH" "PRAGMA integrity_check;" | grep -q "ok"; then
    log_message "❌ ERROR: Backup integrity check failed!"
    exit 1
fi

# Get backup stats
BACKUP_INVOICES=$(sqlite3 "$BACKUP_PATH" "SELECT COUNT(*) FROM faktury;" 2>/dev/null || echo "ERROR")
BACKUP_PAID=$(sqlite3 "$BACKUP_PATH" "SELECT COUNT(*) FROM faktury WHERE status_platnosci = 'Opłacona';" 2>/dev/null || echo "ERROR")

log_message "📊 Backup contains: $BACKUP_INVOICES invoices ($BACKUP_PAID paid)"

# Create safety backup of current database
SAFETY_BACKUP="/opt/faktury-app/data/SAFETY-BACKUP-$(date +%Y%m%d-%H%M%S).db"
log_message "🛡️  Creating safety backup of current database: $SAFETY_BACKUP"

if [ -f "$DB_FILE" ]; then
    cp "$DB_FILE" "$SAFETY_BACKUP"
    log_message "✅ Safety backup created: $SAFETY_BACKUP"
else
    log_message "⚠️  Current database not found - proceeding with restore"
fi

# Confirm restore
echo ""
echo "⚠️  RESTORE CONFIRMATION:"
echo "  Source backup: $BACKUP_NAME"
echo "  Backup contains: $BACKUP_INVOICES invoices ($BACKUP_PAID paid)" 
echo "  Target database: $DB_FILE"
echo "  Safety backup: $SAFETY_BACKUP"
echo ""
read -p "Are you sure you want to restore this backup? (yes/no): " confirm

if [ "$confirm" != "yes" ]; then
    log_message "❌ Restore cancelled by user"
    echo "Restore cancelled."
    exit 0
fi

# Perform restore
log_message "🔄 Starting database restore from: $BACKUP_NAME"

if cp "$BACKUP_PATH" "$DB_FILE"; then
    log_message "✅ Database restore completed successfully"
    
    # Set proper permissions
    chmod 660 "$DB_FILE"
    chown faktury:faktury "$DB_FILE" 2>/dev/null || true
    
    # Verify restored database
    if sqlite3 "$DB_FILE" "PRAGMA integrity_check;" | grep -q "ok"; then
        RESTORED_INVOICES=$(sqlite3 "$DB_FILE" "SELECT COUNT(*) FROM faktury;" 2>/dev/null || echo "ERROR")
        RESTORED_PAID=$(sqlite3 "$DB_FILE" "SELECT COUNT(*) FROM faktury WHERE status_platnosci = 'Opłacona';" 2>/dev/null || echo "ERROR")
        
        log_message "✅ Restored database verified: $RESTORED_INVOICES invoices ($RESTORED_PAID paid)"
        
        echo ""
        echo "✅ DATABASE RESTORE SUCCESSFUL!"
        echo "  Restored from: $BACKUP_NAME"
        echo "  Total invoices: $RESTORED_INVOICES"
        echo "  Paid invoices: $RESTORED_PAID"
        echo "  Safety backup saved: $SAFETY_BACKUP"
        
    else
        log_message "❌ ERROR: Restored database failed integrity check!"
        echo ""
        echo "❌ RESTORE FAILED - Database integrity check failed!"
        
        # Restore safety backup if available
        if [ -f "$SAFETY_BACKUP" ]; then
            log_message "🔄 Restoring safety backup..."
            cp "$SAFETY_BACKUP" "$DB_FILE"
            log_message "✅ Safety backup restored"
            echo "  Safety backup has been restored."
        fi
        exit 1
    fi
    
else
    log_message "❌ ERROR: Failed to restore database from backup"
    echo ""
    echo "❌ RESTORE FAILED - Unable to copy backup file!"
    exit 1
fi

log_message "✅ Database restore process completed"
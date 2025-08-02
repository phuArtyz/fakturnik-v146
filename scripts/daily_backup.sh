#!/bin/bash
# 🔄 Daily Automatic Backup Script for Fakturnik
# Runs daily to backup critical data files

set -e

BACKUP_DIR="/opt/faktury-app/backups"
DATE=$(date +"%Y%m%d_%H%M%S")
BACKUP_NAME="daily_backup_${DATE}.tar.gz"

echo "🔄 Starting daily backup at $(date)"

# Create backup directory if not exists
mkdir -p "$BACKUP_DIR"

# Create backup with critical files
cd /opt/faktury-app
tar -czf "$BACKUP_DIR/$BACKUP_NAME" \
    --exclude='venv' \
    --exclude='__pycache__' \
    --exclude='*.pyc' \
    --exclude='*.log' \
    --exclude='uploads' \
    --exclude='archive' \
    --exclude='generated_invoices' \
    system_memory.json \
    fakturnik.json \
    kontrahenci_baza.json \
    parser_learning.json \
    parser_memory.json \
    monthly_balances.json \
    revenue_entries.json \
    agent_invoices.json \
    data/fakturnik.db \
    data/users.json \
    currency_cache.json

echo "✅ Backup created: $BACKUP_NAME"
echo "📁 Size: $(du -h "$BACKUP_DIR/$BACKUP_NAME" | cut -f1)"

# Keep only last 7 days of backups
cd "$BACKUP_DIR"
find . -name "daily_backup_*.tar.gz" -mtime +7 -delete
echo "🗑️ Old backups cleaned (kept last 7 days)"

# Verify backup integrity
tar -tzf "$BACKUP_NAME" > /dev/null
echo "✅ Backup integrity verified"

echo "🎉 Daily backup completed successfully!"
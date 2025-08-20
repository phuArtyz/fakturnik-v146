#!/bin/bash

# 🔍 PRODUCTION DATABASE MONITORING SCRIPT

echo "🔍 SPRAWDZAM BAZĘ PRODUKCYJNĄ..."
echo "📅 $(date)"

# Sprawdź ostatnie faktury
echo "📊 OSTATNIE 5 FAKTUR:"
ssh root@134.122.80.166 "cd /opt/faktury-app && sqlite3 data/fakturnik.db 'SELECT id, kontrahent, kwota_brutto, data_wystawienia, created_at FROM faktury WHERE deleted_at IS NULL ORDER BY id DESC LIMIT 5;'"

echo ""
echo "📈 STATYSTYKI BAZY:"
echo "Wszystkie faktury:"
ssh root@134.122.80.166 "cd /opt/faktury-app && sqlite3 data/fakturnik.db 'SELECT COUNT(*) FROM faktury WHERE deleted_at IS NULL;'"

echo "Najwyższe ID:"
ssh root@134.122.80.166 "cd /opt/faktury-app && sqlite3 data/fakturnik.db 'SELECT MAX(id) FROM faktury;'"

echo "Faktury z dzisiaj:"
ssh root@134.122.80.166 "cd /opt/faktury-app && sqlite3 data/fakturnik.db 'SELECT COUNT(*) FROM faktury WHERE DATE(created_at) = DATE(\"now\");'"

echo ""
echo "🗃️ BACKUPY:"
ssh root@134.122.80.166 "cd /opt/faktury-app && ls -la data/backup-*.db | tail -3"
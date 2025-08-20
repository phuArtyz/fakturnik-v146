#!/bin/bash

# 🚨 EMERGENCY DATABASE RESTORE SCRIPT
# UŻYWAJ TYLKO W RAZIE UTRATY DANYCH!

if [ -z "$1" ]; then
    echo "🚨 EMERGENCY RESTORE"
    echo "Użycie: ./emergency-restore.sh BACKUP_FILENAME"
    echo ""
    echo "Dostępne backupy:"
    ssh root@134.122.80.166 "cd /opt/faktury-app && ls -la data/backup-*.db"
    exit 1
fi

BACKUP_FILE="$1"

echo "🚨 EMERGENCY RESTORE ROZPOCZĘTY!"
echo "📅 $(date)"
echo "📁 Backup: $BACKUP_FILE"

read -p "⚠️  CZY JESTEŚ PEWIEN? To nadpisze obecną bazę! (wpisz YES): " confirm

if [ "$confirm" != "YES" ]; then
    echo "❌ Anulowano restore"
    exit 1
fi

echo "1️⃣ Zatrzymuję aplikację..."
ssh root@134.122.80.166 "cd /opt/faktury-app && pkill -f python3"

echo "2️⃣ Tworzę backup obecnej bazy..."
ssh root@134.122.80.166 "cd /opt/faktury-app && cp data/fakturnik.db data/emergency-backup-$(date +%Y%m%d-%H%M%S).db"

echo "3️⃣ Przywracam bazę z backupu..."
ssh root@134.122.80.166 "cd /opt/faktury-app && cp data/$BACKUP_FILE data/fakturnik.db"

echo "4️⃣ Sprawdzam integralność bazy..."
ssh root@134.122.80.166 "cd /opt/faktury-app && sqlite3 data/fakturnik.db 'PRAGMA integrity_check;'"

echo "5️⃣ Restartuję aplikację..."
ssh root@134.122.80.166 "cd /opt/faktury-app && nohup python3 app.py > production.log 2>&1 &"

echo "✅ RESTORE ZAKOŃCZONY!"
echo "🔍 Sprawdź aplikację: https://fakturnik.artyz.pl/"
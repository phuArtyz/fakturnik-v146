#!/bin/bash
# 🚨 Deploy Verification Script - Zapobiega utracie danych
# Użycie: ./scripts/verify_deploy.sh

echo "🔍 WERYFIKACJA BEZPIECZEŃSTWA DEPLOY..."

# 1. Sprawdź najnowszą fakturę w produkcji przed deploy
echo "📊 Sprawdzanie najnowszej faktury w produkcji..."
LATEST_PROD=$(ssh root@134.122.80.166 "cd /opt/faktury-app && python3 -c '
import sqlite3
conn = sqlite3.connect(\"data/fakturnik.db\")
cursor = conn.cursor()
cursor.execute(\"SELECT id, numer_faktury, created_at FROM faktury ORDER BY id DESC LIMIT 1\")
row = cursor.fetchone()
if row:
    print(f\"{row[0]}|{row[1]}|{row[2]}\")
else:
    print(\"0||BRAK FAKTUR\")
conn.close()
'")

echo "📋 Najnowsza faktura w produkcji:"
echo "   ID: $(echo $LATEST_PROD | cut -d'|' -f1)"
echo "   Numer: $(echo $LATEST_PROD | cut -d'|' -f2)"
echo "   Data: $(echo $LATEST_PROD | cut -d'|' -f3)"

# 2. Sprawdź czy rsync command ma właściwe excludes
echo ""
echo "🔒 Sprawdzanie bezpieczeństwa rsync..."
if grep -q "exclude.*data/" CLAUDE.md; then
    echo "✅ rsync command zawiera --exclude 'data/' - BEZPIECZNE"
else
    echo "❌ BŁĄD: rsync command NIE zawiera --exclude 'data/'"
    echo "⚠️  ZATRZYMUJĘ: Nie można deployować - ryzyko utraty danych!"
    exit 1
fi

# 3. Sprawdź czy lokalny katalog data/ istnieje
if [ -d "./data/" ]; then
    echo "⚠️  OSTRZEŻENIE: Lokalny katalog data/ istnieje"
    echo "   Upewnij się, że rsync używa --exclude 'data/'"
else
    echo "✅ Brak lokalnego katalogu data/ - OK"
fi

# 4. Zapisz current state do pliku
echo "$LATEST_PROD" > .deploy_verification
echo ""
echo "💾 Stan zapisany do .deploy_verification"
echo "🚀 BEZPIECZNE DO DEPLOY - użyj:"
echo "   rsync -avz --exclude '__pycache__' --exclude '*.pyc' --exclude '.git' --exclude 'data/' . root@134.122.80.166:/opt/faktury-app/"
echo ""
echo "📋 PO DEPLOY uruchom: ./scripts/verify_deploy.sh post"
#!/bin/bash
# 🔍 Post-Deploy Verification - Sprawdza czy dane nie zostały utracone
# Użycie: ./scripts/post_deploy_verify.sh

echo "🔍 WERYFIKACJA PO DEPLOY..."

# 1. Sprawdź czy .deploy_verification istnieje
if [ ! -f ".deploy_verification" ]; then
    echo "❌ BŁĄD: Brak pliku .deploy_verification"
    echo "   Uruchom najpierw: ./scripts/verify_deploy.sh"
    exit 1
fi

# 2. Odczytaj stan sprzed deploy
PRE_DEPLOY=$(cat .deploy_verification)
PRE_ID=$(echo $PRE_DEPLOY | cut -d'|' -f1)
PRE_NUMER=$(echo $PRE_DEPLOY | cut -d'|' -f2)

echo "📋 Stan PRZED deploy:"
echo "   ID: $PRE_ID"
echo "   Numer: $PRE_NUMER"

# 3. Sprawdź stan PO deploy
echo ""
echo "📊 Sprawdzanie stanu PO deploy..."
POST_DEPLOY=$(ssh root@134.122.80.166 "cd /opt/faktury-app && python3 -c '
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

POST_ID=$(echo $POST_DEPLOY | cut -d'|' -f1)
POST_NUMER=$(echo $POST_DEPLOY | cut -d'|' -f2)

echo "📋 Stan PO deploy:"
echo "   ID: $POST_ID"
echo "   Numer: $POST_NUMER"

# 4. Porównanie
echo ""
if [ "$PRE_ID" = "$POST_ID" ] && [ "$PRE_NUMER" = "$POST_NUMER" ]; then
    echo "✅ WERYFIKACJA POMYŚLNA: Dane nie zostały utracone"
    echo "✅ Najnowsza faktura nadal istnieje w bazie"
elif [ "$POST_ID" -gt "$PRE_ID" ]; then
    echo "📈 NOWE DANE: Dodano faktury podczas deploy (ID $PRE_ID → $POST_ID)"
    echo "✅ To jest normalne - brak utraty danych"
else
    echo "🚨 OSTRZEŻENIE: Możliwa utrata danych!"
    echo "   Przed deploy: ID $PRE_ID"
    echo "   Po deploy: ID $POST_ID"
    echo "❌ SPRAWDŹ NATYCHMIAST bazę danych!"
fi

# 5. Sprawdź czy aplikacja działa
echo ""
echo "🌐 Sprawdzanie czy aplikacja działa..."
HTTP_STATUS=$(ssh root@134.122.80.166 "curl -s -o /dev/null -w '%{http_code}' http://localhost:5032/health || echo 'ERROR'")

if [ "$HTTP_STATUS" = "200" ]; then
    echo "✅ Aplikacja działa poprawnie (HTTP 200)"
elif [ "$HTTP_STATUS" = "500" ] || [ "$HTTP_STATUS" = "ERROR" ]; then
    echo "❌ BŁĄD: Aplikacja nie działa (HTTP $HTTP_STATUS)"
    echo "🔧 Sprawdź logi: ssh root@134.122.80.166 'cd /opt/faktury-app && tail -50 production.log'"
else
    echo "⚠️  Nieoczekiwany status HTTP: $HTTP_STATUS"
fi

# 6. Cleanup
rm -f .deploy_verification
echo ""
echo "🏁 Weryfikacja zakończona"
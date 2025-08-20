#!/bin/bash

# 🚨 SAFE DEPLOY SCRIPT - Z OCHRONĄ BAZY DANYCH
# Ten script NIE dotyka żadnych danych!

echo "🚨 SAFE DEPLOY - ROZPOCZYNAM..."
echo "📅 Data: $(date)"

# 1. Backup bazy PRZED deployem
echo "1️⃣ Tworzę backup bazy danych..."
ssh root@134.122.80.166 "cd /opt/faktury-app && cp data/fakturnik.db data/backup-before-deploy-$(date +%Y%m%d-%H%M%S).db"

# 2. Sprawdź liczbę faktur PRZED deployem
echo "2️⃣ Liczba faktur PRZED deploy:"
ssh root@134.122.80.166 "cd /opt/faktury-app && sqlite3 data/fakturnik.db 'SELECT COUNT(*) FROM faktury WHERE deleted_at IS NULL;'"

# 3. Deploy TYLKO kodu (BEZ danych)
echo "3️⃣ Deploy kodu (BEZ dotykania bazy)..."
rsync -avz --exclude '__pycache__' --exclude '*.pyc' --exclude '.git' --exclude 'data/' --exclude '*.json' --exclude '*.db' . root@134.122.80.166:/opt/faktury-app/

# 4. Restart aplikacji
echo "4️⃣ Restart aplikacji..."
ssh root@134.122.80.166 "cd /opt/faktury-app && pkill -f 'python3.*app.py' && sleep 2 && nohup python3 app.py > production.log 2>&1 &"

# 5. Sprawdź liczbę faktur PO deploy
echo "5️⃣ Czekam 5 sekund na restart..."
sleep 5

echo "6️⃣ Liczba faktur PO deploy:"
ssh root@134.122.80.166 "cd /opt/faktury-app && sqlite3 data/fakturnik.db 'SELECT COUNT(*) FROM faktury WHERE deleted_at IS NULL;'"

# 7. Weryfikacja że aplikacja działa
echo "7️⃣ Weryfikacja aplikacji..."
if ssh root@134.122.80.166 "ps aux | grep -E 'python3.*app.py' | grep -v grep > /dev/null"; then
    echo "✅ Aplikacja uruchomiona poprawnie!"
    
    # Sprawdź czy odpowiada na HTTP
    if curl -s -o /dev/null -w "%{http_code}" http://134.122.80.166/ | grep -q "302"; then
        echo "✅ Aplikacja odpowiada na HTTP (redirect do /auth/login)"
    else
        echo "⚠️ UWAGA: Aplikacja może nie odpowiadać prawidłowo na HTTP!"
    fi
else
    echo "❌ BŁĄD: Aplikacja nie działa! Sprawdź logi."
    ssh root@134.122.80.166 "tail -20 /opt/faktury-app/production.log"
fi

echo "✅ SAFE DEPLOY ZAKOŃCZONY!"
echo "🔍 Sprawdź czy faktury się zgadzają przed i po deploy"
echo "🌐 Aplikacja dostępna pod: https://fakturnik.artyz.pl/"
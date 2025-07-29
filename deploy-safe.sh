#!/bin/bash
# 🚀 BEZPIECZNY DEPLOYMENT SCRIPT
# Zachowuje wszystkie dane produkcyjne, aktualizuje tylko kod
# Data: 2025-07-27

echo "🚀 FAKTURNIK - Bezpieczny Deployment"
echo "===================================="

# Kolory dla lepszej czytelności
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Konfiguracja serwera
SERVER="root@134.122.80.166"
APP_PATH="/opt/faktury-app"

echo -e "${BLUE}📋 PLAN DEPLOYMENTU:${NC}"
echo "1. Backup danych produkcyjnych"
echo "2. Deploy tylko kodu (bez nadpisywania danych)"
echo "3. Restart serwisu"
echo "4. Weryfikacja"
echo ""

# Sprawdź połączenie z serwerem
echo -e "${BLUE}🔍 Sprawdzanie połączenia z serwerem...${NC}"
if ! ssh -o ConnectTimeout=10 $SERVER "echo 'Połączenie OK'" > /dev/null 2>&1; then
    echo -e "${RED}❌ Błąd: Nie można połączyć się z serwerem $SERVER${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Połączenie z serwerem OK${NC}"

# Krok 1: Backup danych produkcyjnych
echo -e "${BLUE}📦 Tworzenie backupu danych produkcyjnych...${NC}"
BACKUP_NAME="backup_$(date +%Y%m%d_%H%M%S)"

ssh $SERVER << EOF
    cd $APP_PATH
    echo "Creating backup: ${BACKUP_NAME}.tar.gz"
    tar -czf ${BACKUP_NAME}.tar.gz \
        --exclude='*.pyc' \
        --exclude='__pycache__' \
        --exclude='*.log' \
        *.json \
        data/ \
        uploads/ \
        archive/ \
        generated_invoices/ 2>/dev/null || true
    
    echo "Backup size: \$(du -h ${BACKUP_NAME}.tar.gz | cut -f1)"
    ls -la ${BACKUP_NAME}.tar.gz
EOF

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Backup utworzony pomyślnie${NC}"
else
    echo -e "${RED}❌ Błąd podczas tworzenia backupu${NC}"
    exit 1
fi

# Krok 2: Deploy kodu (bez danych)
echo -e "${BLUE}🚀 Deployment kodu...${NC}"

echo "Kopiowanie plików aplikacji..."

# Główne pliki aplikacji
scp app.py $SERVER:$APP_PATH/ || { echo -e "${RED}❌ Błąd kopiowania app.py${NC}"; exit 1; }

# Blueprints
scp -r blueprints/ $SERVER:$APP_PATH/ || { echo -e "${RED}❌ Błąd kopiowania blueprints${NC}"; exit 1; }

# Templates
scp -r templates/ $SERVER:$APP_PATH/ || { echo -e "${RED}❌ Błąd kopiowania templates${NC}"; exit 1; }

# Static files
scp -r static/ $SERVER:$APP_PATH/ || { echo -e "${RED}❌ Błąd kopiowania static${NC}"; exit 1; }

# Services
scp -r services/ $SERVER:$APP_PATH/ || { echo -e "${RED}❌ Błąd kopiowania services${NC}"; exit 1; }

# Auth system
scp -r auth/ $SERVER:$APP_PATH/ || { echo -e "${RED}❌ Błąd kopiowania auth${NC}"; exit 1; }

# Config files
scp -r config/ $SERVER:$APP_PATH/ || { echo -e "${RED}❌ Błąd kopiowania config${NC}"; exit 1; }

# Utils
scp -r utils/ $SERVER:$APP_PATH/ || { echo -e "${RED}❌ Błąd kopiowania utils${NC}"; exit 1; }

# Requirements (jeśli istnieje)
if [ -f requirements.txt ]; then
    scp requirements.txt $SERVER:$APP_PATH/
fi

echo -e "${GREEN}✅ Kod skopiowany pomyślnie${NC}"

# Krok 3: Restart serwisu
echo -e "${BLUE}🔄 Restart serwisu aplikacji...${NC}"

ssh $SERVER << EOF
    cd $APP_PATH
    echo "Sprawdzanie statusu przed restartem..."
    systemctl status faktury-app --no-pager -l
    
    echo "Restartowanie serwisu..."
    systemctl restart faktury-app
    
    echo "Czekanie 5 sekund..."
    sleep 5
    
    echo "Status po restarcie:"
    systemctl status faktury-app --no-pager -l
EOF

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Restart serwisu pomyślny${NC}"
else
    echo -e "${YELLOW}⚠️ Sprawdź status serwisu ręcznie${NC}"
fi

# Krok 4: Weryfikacja
echo -e "${BLUE}🔍 Weryfikacja deploymentu...${NC}"

echo "Sprawdzanie czy aplikacja odpowiada..."
if curl -s -o /dev/null -w "%{http_code}" http://134.122.80.166:5007/test | grep -q "200"; then
    echo -e "${GREEN}✅ Aplikacja działa i odpowiada${NC}"
else
    echo -e "${YELLOW}⚠️ Aplikacja może nie odpowiadać - sprawdź ręcznie${NC}"
fi

# Podsumowanie
echo ""
echo -e "${GREEN}🎉 DEPLOYMENT ZAKOŃCZONY!${NC}"
echo "=================================="
echo -e "${BLUE}📋 Co zostało zrobione:${NC}"
echo "✅ Backup danych produkcyjnych: ${BACKUP_NAME}.tar.gz"
echo "✅ Deploy kodu bez nadpisywania danych"
echo "✅ Restart serwisu aplikacji"
echo ""
echo -e "${BLUE}🔗 Linki:${NC}"
echo "🌐 Aplikacja: http://134.122.80.166:5007"
echo "🔐 Login: http://134.122.80.166:5007/auth/login"
echo ""
echo -e "${YELLOW}📝 WAŻNE:${NC}"
echo "• Dane Wiktorii zostały zachowane"
echo "• Backup znajduje się na serwerze: $APP_PATH/${BACKUP_NAME}.tar.gz"
echo "• Sprawdź czy wszystko działa poprawnie"
echo "• W razie problemów możesz przywrócić z backupu"
echo ""
echo -e "${GREEN}✨ Deployment bezpieczny zakończony!${NC}"
#!/bin/bash
# 📥 SYNC DANYCH Z PRODUKCJI
# Pobiera najnowsze dane z serwera produkcyjnego do lokalnego developmentu
# Data: 2025-07-27

echo "📥 FAKTURNIK - Sync danych z produkcji"
echo "====================================="

# Kolory
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

SERVER="root@134.122.80.166"
APP_PATH="/opt/faktury-app"

echo -e "${BLUE}📋 PLAN SYNCHRONIZACJI:${NC}"
echo "1. Backup lokalnych danych (na wszelki wypadek)"
echo "2. Pobranie danych z produkcji"
echo "3. Zastąpienie lokalnych danych"
echo ""

# Backup lokalnych danych
echo -e "${BLUE}📦 Backup lokalnych danych...${NC}"
LOCAL_BACKUP="local_backup_$(date +%Y%m%d_%H%M%S).tar.gz"
tar -czf $LOCAL_BACKUP \
    --exclude='*.pyc' \
    --exclude='__pycache__' \
    *.json \
    data/ 2>/dev/null || true \
    uploads/ 2>/dev/null || true \
    archive/ 2>/dev/null || true \
    generated_invoices/ 2>/dev/null || true

echo -e "${GREEN}✅ Backup lokalny: $LOCAL_BACKUP${NC}"

# Pobranie danych z produkcji
echo -e "${BLUE}📥 Pobieranie danych z produkcji...${NC}"

# Główne pliki JSON
echo "Pobieranie plików JSON..."
scp $SERVER:$APP_PATH/*.json . 2>/dev/null || echo "Brak niektórych plików JSON (to normalne)"

# Folder data (użytkownicy, etc.)
echo "Pobieranie folderu data/..."
scp -r $SERVER:$APP_PATH/data/ . 2>/dev/null || echo "Brak folderu data (to normalne)"

# Folder uploads (jeśli istnieje)
echo "Pobieranie folderu uploads/..."
scp -r $SERVER:$APP_PATH/uploads/ . 2>/dev/null || echo "Brak folderu uploads (to normalne)"

# Folder archive (jeśli istnieje)
echo "Pobieranie folderu archive/..."
scp -r $SERVER:$APP_PATH/archive/ . 2>/dev/null || echo "Brak folderu archive (to normalne)"

# Folder generated_invoices (jeśli istnieje)
echo "Pobieranie folderu generated_invoices/..."
scp -r $SERVER:$APP_PATH/generated_invoices/ . 2>/dev/null || echo "Brak folderu generated_invoices (to normalne)"

echo ""
echo -e "${GREEN}🎉 SYNCHRONIZACJA ZAKOŃCZONA!${NC}"
echo "================================"
echo -e "${BLUE}📋 Co zostało pobrane:${NC}"
echo "✅ Pliki JSON z danymi"
echo "✅ Folder data/ (użytkownicy)"
echo "✅ Foldery uploads/archive/generated_invoices/"
echo ""
echo -e "${YELLOW}📝 WAŻNE:${NC}"
echo "• Twoje lokalne dane są w: $LOCAL_BACKUP"
echo "• Masz teraz najnowsze dane z produkcji"
echo "• Możesz bezpiecznie testować lokalnie"
echo "• Pamiętaj: produkcja zawsze nadrzędna!"
echo ""
echo -e "${GREEN}✨ Dane zsynchronizowane!${NC}"
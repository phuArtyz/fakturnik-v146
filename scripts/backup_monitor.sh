#!/bin/bash
# 📊 MONITOR BACKUPÓW - FAKTURNIK
# Sprawdza status backupów i wysyła alerty
# Author: Claude Code Assistant  
# Created: 2025-08-01

set -e

BACKUP_DIR="/opt/faktury-app/backups"
TODAY=$(date +"%Y-%m-%d")
YESTERDAY=$(date -d "yesterday" +"%Y-%m-%d")

# Kolory
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}📊 MONITOR BACKUPÓW - $TODAY${NC}"

# ===== SPRAWDŹ OSTATNI BACKUP =====
latest_backup=$(find "$BACKUP_DIR" -name "daily_backup_*.tar.gz" -printf "%T@ %p\n" 2>/dev/null | sort -nr | head -1 | cut -d' ' -f2-)

if [ -n "$latest_backup" ]; then
    backup_date=$(stat -c %y "$latest_backup" | cut -d' ' -f1)
    backup_size=$(du -h "$latest_backup" | cut -f1)
    
    echo -e "${GREEN}✅ Ostatni backup:${NC}"
    echo -e "   📄 $(basename "$latest_backup")"
    echo -e "   📅 Data: $backup_date"  
    echo -e "   💾 Rozmiar: $backup_size"
    
    # Sprawdź czy backup jest z dzisiaj lub wczoraj
    if [[ "$backup_date" == "$TODAY" ]] || [[ "$backup_date" == "$YESTERDAY" ]]; then
        echo -e "${GREEN}   ✅ Backup aktualny${NC}"
        backup_ok=true
    else
        echo -e "${RED}   ❌ Backup przestarzały (starszy niż wczoraj)${NC}"
        backup_ok=false
    fi
else
    echo -e "${RED}❌ BRAK BACKUPÓW!${NC}"
    backup_ok=false
fi

# ===== SPRAWDŹ INTEGRALNOŚĆ =====
if [ -n "$latest_backup" ]; then
    echo -e "\n${BLUE}🔍 Weryfikacja integralności...${NC}"
    if tar -tzf "$latest_backup" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Integralność: OK${NC}"
        integrity_ok=true
    else
        echo -e "${RED}❌ Integralność: BŁĄD${NC}" 
        integrity_ok=false
    fi
fi

# ===== SPRAWDŹ KRYTYCZNE PLIKI =====
echo -e "\n${BLUE}📋 Sprawdzenie krytycznych plików:${NC}"

cd /opt/faktury-app

critical_files=(
    "data/fakturnik.db"
    "data/users.json"  
    "system_memory.json"
    "fakturnik.json"
    "monthly_balances.json"
    "revenue_entries.json"
)

all_files_ok=true
for file in "${critical_files[@]}"; do
    if [ -f "$file" ]; then
        size=$(du -h "$file" | cut -f1)
        modified=$(stat -c %y "$file" | cut -d' ' -f1)
        echo -e "${GREEN}   ✅ $file ($size, mod: $modified)${NC}"
    else
        echo -e "${RED}   ❌ BRAK: $file${NC}"
        all_files_ok=false
    fi
done

# ===== PODSUMOWANIE I ALERTY =====
echo -e "\n${BLUE}📊 PODSUMOWANIE MONITOROWANIA:${NC}"

if $backup_ok && $integrity_ok && $all_files_ok; then
    echo -e "${GREEN}🎉 STATUS: WSZYSTKO OK${NC}"
    echo -e "${GREEN}   ✅ Backup aktualny i sprawny${NC}"
    echo -e "${GREEN}   ✅ Integralność potwierdzona${NC}" 
    echo -e "${GREEN}   ✅ Wszystkie krytyczne pliki obecne${NC}"
    exit 0
else
    echo -e "${RED}⚠️ STATUS: PROBLEMY WYKRYTE${NC}"
    
    if ! $backup_ok; then
        echo -e "${RED}   ❌ Problem z backupem${NC}"
    fi
    
    if ! $integrity_ok; then
        echo -e "${RED}   ❌ Problem z integralnością${NC}"
    fi
    
    if ! $all_files_ok; then
        echo -e "${RED}   ❌ Brakujące krytyczne pliki${NC}"
    fi
    
    echo -e "\n${YELLOW}🚨 WYMAGANA INTERWENCJA!${NC}"
    
    # TODO: Dodaj wysyłanie emaila/webhook gdy będzie potrzebne
    # curl -X POST webhook_url -d "Backup alert: Problems detected"
    
    exit 1
fi
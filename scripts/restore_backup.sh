#!/bin/bash
# 🔄 PRZYWRACANIE Z BACKUPU - FAKTURNIK  
# Bezpieczne przywracanie danych z kopii zapasowej
# Author: Claude Code Assistant
# Created: 2025-08-01

set -e

BACKUP_DIR="/opt/faktury-app/backups"
APP_DIR="/opt/faktury-app"
RESTORE_DIR="/tmp/fakturnik_restore_$(date +%s)"

# Kolory
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

show_usage() {
    echo -e "${BLUE}🔄 PRZYWRACANIE Z BACKUPU - Fakturnik${NC}"
    echo ""
    echo "Użycie:"
    echo "  $0 [opcje] [plik_backup.tar.gz]"
    echo ""
    echo "Opcje:"
    echo "  -l, --list          Pokaż dostępne backupy"
    echo "  -i, --interactive   Interaktywny wybór backupu"
    echo "  -t, --test         Testuj backup bez przywracania"
    echo "  -h, --help         Pokaż tę pomoc"
    echo ""
    echo "Przykłady:"
    echo "  $0 --list                                    # Lista backupów"
    echo "  $0 --interactive                             # Wybierz interaktywnie"
    echo "  $0 daily_backup_20250801_120000.tar.gz      # Przywróć konkretny backup"
    echo ""
}

list_backups() {
    echo -e "${BLUE}📋 DOSTĘPNE BACKUPY:${NC}"
    echo ""
    
    # Znajdź wszystkie backupy i sortuj po dacie
    find "$BACKUP_DIR" -name "*.tar.gz" -printf "%T@ %p\n" 2>/dev/null | sort -nr | while read timestamp filepath; do
        if [ -f "$filepath" ]; then
            filename=$(basename "$filepath")
            date_created=$(date -d @${timestamp%.*} +"%Y-%m-%d %H:%M")
            size=$(du -h "$filepath" | cut -f1)
            
            # Sprawdź integralność
            if tar -tzf "$filepath" > /dev/null 2>&1; then
                status="${GREEN}✅ OK${NC}"
            else
                status="${RED}❌ USZKODZONY${NC}"
            fi
            
            echo -e "  📄 ${YELLOW}$filename${NC}"
            echo -e "     📅 $date_created | 💾 $size | $status"
            echo ""
        fi
    done
}

test_backup() {
    local backup_file="$1"
    
    echo -e "${BLUE}🧪 TESTOWANIE BACKUPU: $(basename "$backup_file")${NC}"
    
    # Test integralności
    echo -e "${BLUE}🔍 Test integralności...${NC}"
    if tar -tzf "$backup_file" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Integralność: OK${NC}"
    else
        echo -e "${RED}❌ Integralność: BŁĄD${NC}"
        return 1
    fi
    
    # Lista plików w backupie
    echo -e "\n${BLUE}📋 Zawartość backupu:${NC}"
    tar -tzf "$backup_file" | head -20
    
    if [ $(tar -tzf "$backup_file" | wc -l) -gt 20 ]; then
        echo "... i więcej plików"
    fi
    
    # Sprawdź czy zawiera krytyczne pliki
    echo -e "\n${BLUE}🔍 Sprawdzenie krytycznych plików:${NC}"
    critical_files=(
        "data/fakturnik.db"
        "data/users.json"
        "system_memory.json"
        "fakturnik.json"
    )
    
    all_critical_present=true
    for file in "${critical_files[@]}"; do
        if tar -tzf "$backup_file" | grep -q "^${file}$"; then
            echo -e "${GREEN}   ✅ $file${NC}"
        else
            echo -e "${RED}   ❌ BRAK: $file${NC}"
            all_critical_present=false
        fi
    done
    
    if $all_critical_present; then
        echo -e "\n${GREEN}🎉 BACKUP TESTOWANY POMYŚLNIE!${NC}"
        return 0
    else
        echo -e "\n${RED}⚠️ BACKUP NIEKOMPLETNY - brakuje krytycznych plików${NC}"
        return 1
    fi
}

interactive_restore() {
    echo -e "${BLUE}🎯 INTERAKTYWNE PRZYWRACANIE${NC}"
    echo ""
    
    # Pokaż listę backupów z numerami
    backups=($(find "$BACKUP_DIR" -name "*.tar.gz" -printf "%T@ %p\n" 2>/dev/null | sort -nr | cut -d' ' -f2-))
    
    if [ ${#backups[@]} -eq 0 ]; then
        echo -e "${RED}❌ Brak dostępnych backupów!${NC}"
        exit 1
    fi
    
    echo "Dostępne backupy:"
    for i in "${!backups[@]}"; do
        filename=$(basename "${backups[$i]}")
        timestamp=$(stat -c %Y "${backups[$i]}")
        date_created=$(date -d @$timestamp +"%Y-%m-%d %H:%M")
        size=$(du -h "${backups[$i]}" | cut -f1)
        
        echo -e "$((i+1)). ${YELLOW}$filename${NC} (${date_created}, $size)"
    done
    
    echo ""
    read -p "Wybierz numer backupu (1-${#backups[@]}): " choice
    
    if [[ "$choice" =~ ^[0-9]+$ ]] && [ "$choice" -ge 1 ] && [ "$choice" -le ${#backups[@]} ]; then
        selected_backup="${backups[$((choice-1))]}"
        echo -e "\n${GREEN}✅ Wybrano: $(basename "$selected_backup")${NC}"
        
        # Test przed przywróceniem
        if test_backup "$selected_backup"; then
            echo ""
            read -p "Czy chcesz przywrócić ten backup? (tak/nie): " confirm
            if [[ "$confirm" =~ ^(tak|t|yes|y)$ ]]; then
                restore_backup "$selected_backup"
            else
                echo -e "${YELLOW}Anulowano.${NC}"
            fi
        else
            echo -e "${RED}❌ Backup uszkodzony - anulowano przywracanie${NC}"
            exit 1
        fi
    else
        echo -e "${RED}❌ Nieprawidłowy wybór${NC}"
        exit 1
    fi
}

restore_backup() {
    local backup_file="$1"
    
    echo -e "${BLUE}🔄 PRZYWRACANIE Z BACKUPU: $(basename "$backup_file")${NC}"
    echo ""
    
    # Sprawdź czy backup istnieje
    if [ ! -f "$backup_file" ]; then
        echo -e "${RED}❌ Plik backupu nie istnieje: $backup_file${NC}"
        exit 1
    fi
    
    # Test integralności przed przywróceniem
    if ! test_backup "$backup_file"; then
        echo -e "${RED}❌ Backup uszkodzony - przywracanie anulowane${NC}"
        exit 1
    fi
    
    # Ostrzeżenie
    echo -e "${RED}⚠️ UWAGA: To nadpisze obecne dane!${NC}"
    echo -e "${YELLOW}Upewnij się, że masz aktualne backupy obecnych danych.${NC}"
    echo ""
    read -p "Czy na pewno chcesz kontynuować? (TAK - potwierdź wielkimi literami): " final_confirm
    
    if [ "$final_confirm" != "TAK" ]; then
        echo -e "${YELLOW}Anulowano przywracanie.${NC}"
        exit 0
    fi
    
    # Zatrzymaj serwis
    echo -e "\n${BLUE}🛑 Zatrzymywanie serwisu...${NC}"
    systemctl stop faktury-app || echo -e "${YELLOW}⚠️ Nie udało się zatrzymać serwisu${NC}"
    
    # Backup obecnych danych przed przywróceniem
    echo -e "${BLUE}💾 Backup obecnych danych...${NC}"
    current_backup="/tmp/current_data_backup_$(date +%s).tar.gz"
    cd "$APP_DIR"
    tar -czf "$current_backup" \
        data/fakturnik.db \
        data/users.json \
        system_memory.json \
        fakturnik.json \
        monthly_balances.json \
        revenue_entries.json \
        2>/dev/null || true
    
    echo -e "${GREEN}✅ Obecne dane zapisane w: $current_backup${NC}"
    
    # Przywróć z backupu
    echo -e "${BLUE}📦 Rozpakowywanie backupu...${NC}"
    mkdir -p "$RESTORE_DIR"
    cd "$RESTORE_DIR"
    tar -xzf "$backup_file"
    
    # Kopiuj pliki z zachowaniem uprawnień
    echo -e "${BLUE}📋 Przywracanie plików...${NC}"
    if [ -f "data/fakturnik.db" ]; then
        cp "data/fakturnik.db" "$APP_DIR/data/" && echo -e "${GREEN}   ✅ Baza danych${NC}"
    fi
    
    if [ -f "data/users.json" ]; then  
        cp "data/users.json" "$APP_DIR/data/" && echo -e "${GREEN}   ✅ Użytkownicy${NC}"
    fi
    
    if [ -f "system_memory.json" ]; then
        cp "system_memory.json" "$APP_DIR/" && echo -e "${GREEN}   ✅ System memory${NC}"  
    fi
    
    if [ -f "fakturnik.json" ]; then
        cp "fakturnik.json" "$APP_DIR/" && echo -e "${GREEN}   ✅ Baza AI${NC}"
    fi
    
    if [ -f "monthly_balances.json" ]; then
        cp "monthly_balances.json" "$APP_DIR/" && echo -e "${GREEN}   ✅ Bilanse${NC}"
    fi
    
    if [ -f "revenue_entries.json" ]; then
        cp "revenue_entries.json" "$APP_DIR/" && echo -e "${GREEN}   ✅ Przychody${NC}"
    fi
    
    # Popraw uprawnienia
    echo -e "${BLUE}🔧 Poprawianie uprawnień...${NC}"
    chown -R faktury:faktury "$APP_DIR/data/" 2>/dev/null || true
    chown faktury:faktury "$APP_DIR"/*.json 2>/dev/null || true
    
    # Uruchom serwis
    echo -e "${BLUE}🚀 Uruchamianie serwisu...${NC}"
    systemctl start faktury-app
    sleep 3
    
    if systemctl is-active --quiet faktury-app; then
        echo -e "${GREEN}✅ Serwis uruchomiony${NC}"
    else
        echo -e "${RED}❌ Błąd uruchamiania serwisu${NC}"
        echo -e "${YELLOW}Sprawdź logi: journalctl -u faktury-app${NC}"
    fi
    
    # Czyszczenie
    echo -e "${BLUE}🧹 Czyszczenie plików tymczasowych...${NC}"
    rm -rf "$RESTORE_DIR"
    
    echo -e "\n${GREEN}🎉 PRZYWRACANIE ZAKOŃCZONE!${NC}"
    echo -e "${GREEN}📄 Backup obecnych danych: $current_backup${NC}"
    echo -e "${BLUE}🌐 Sprawdź aplikację: https://fakturnik.artyz.pl${NC}"
}

# ===== GŁÓWNA LOGIKA =====
case "${1:-}" in
    -l|--list)
        list_backups
        ;;
    -i|--interactive) 
        interactive_restore
        ;;
    -t|--test)
        if [ -z "$2" ]; then
            echo -e "${RED}❌ Podaj plik backupu do testowania${NC}"
            show_usage
            exit 1
        fi
        test_backup "$2"
        ;;
    -h|--help|"")
        show_usage
        ;;
    *)
        # Przywracanie konkretnego pliku
        backup_path="$1"
        
        # Jeśli to tylko nazwa pliku, szukaj w katalogu backupów
        if [[ "$backup_path" != /* ]]; then
            backup_path="$BACKUP_DIR/local/$backup_path"
            if [ ! -f "$backup_path" ]; then
                backup_path="$BACKUP_DIR/offsite/$backup_path"
            fi
        fi
        
        restore_backup "$backup_path"
        ;;
esac
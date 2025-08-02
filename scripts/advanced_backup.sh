#!/bin/bash
# 🔐 ZAAWANSOWANY SYSTEM BACKUPÓW - FAKTURNIK
# Wielopoziomowe kopie bezpieczeństwa z weryfikacją
# Author: Claude Code Assistant
# Created: 2025-08-01

set -e

# ===== KONFIGURACJA =====
APP_DIR="/opt/faktury-app"
BACKUP_BASE_DIR="/opt/faktury-app/backups"
LOCAL_BACKUP_DIR="$BACKUP_BASE_DIR/local"
OFFSITE_BACKUP_DIR="$BACKUP_BASE_DIR/offsite" 
GOOGLE_BACKUP_DIR="$BACKUP_BASE_DIR/google"
DATE=$(date +"%Y%m%d_%H%M%S")
DATE_SIMPLE=$(date +"%Y-%m-%d")

# Kolory dla logów
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🔐 ZAAWANSOWANY BACKUP SYSTEM - START${NC}"
echo -e "${BLUE}📅 Data: $DATE_SIMPLE $( date +"%H:%M:%S")${NC}"

# ===== FUNKCJE POMOCNICZE =====
log_info() {
    echo -e "${GREEN}✅ $1${NC}"
}

log_warning() {
    echo -e "${YELLOW}⚠️ $1${NC}"
}

log_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Sprawdź czy katalog istnieje, jeśli nie - utwórz
ensure_dir() {
    if [ ! -d "$1" ]; then
        mkdir -p "$1"
        log_info "Utworzono katalog: $1"
    fi
}

# Weryfikacja integralności archiwum
verify_backup() {
    local backup_file="$1"
    if tar -tzf "$backup_file" > /dev/null 2>&1; then
        local size=$(du -h "$backup_file" | cut -f1)
        log_info "Weryfikacja OK: $(basename "$backup_file") ($size)"
        return 0
    else
        log_error "BŁĄD WERYFIKACJI: $backup_file"
        return 1
    fi
}

# ===== PRZYGOTOWANIE KATALOGÓW =====
log_info "Przygotowywanie katalogów backupu..."
ensure_dir "$LOCAL_BACKUP_DIR"
ensure_dir "$OFFSITE_BACKUP_DIR" 
ensure_dir "$GOOGLE_BACKUP_DIR"

cd "$APP_DIR"

# ===== LISTA KRYTYCZNYCH PLIKÓW =====
CRITICAL_FILES=(
    "data/fakturnik.db"                    # Główna baza SQLite
    "data/users.json"                      # Konta użytkowników
    "system_memory.json"                   # Ajenci, kategorie, lokale
    "fakturnik.json"                       # Baza AI (287 kontrahentów)
    "monthly_balances.json"                # Bilanse miesięczne  
    "revenue_entries.json"                 # Wpisy przychodów
    "agent_invoices.json"                  # Wygenerowane faktury
    "kontrahenci_baza.json"                # Baza kontrahentów
    "parser_learning.json"                 # Nauka parsera AI
    "parser_memory.json"                   # Pamięć parsera
    "currency_cache.json"                  # Cache walut
)

# ===== POZIOM 1: BACKUP LOKALNY (CODZIENNY) =====
log_info "📦 POZIOM 1: Backup lokalny (daily)"

LOCAL_BACKUP_NAME="daily_backup_${DATE}.tar.gz"
LOCAL_BACKUP_PATH="$LOCAL_BACKUP_DIR/$LOCAL_BACKUP_NAME"

tar -czf "$LOCAL_BACKUP_PATH" \
    --exclude='venv' \
    --exclude='__pycache__' \
    --exclude='*.pyc' \
    --exclude='*.log' \
    --exclude='uploads' \
    --exclude='archive' \
    --exclude='generated_invoices' \
    --exclude='backups' \
    "${CRITICAL_FILES[@]}" \
    2>/dev/null

if verify_backup "$LOCAL_BACKUP_PATH"; then
    log_info "Backup lokalny: $LOCAL_BACKUP_NAME"
else
    log_error "KRYTYCZNY BŁĄD: Backup lokalny nieudany!"
    exit 1
fi

# ===== POZIOM 2: BACKUP TYGODNIOWY (NIEDZIELA) =====
if [ $(date +%u) -eq 7 ]; then  # Niedziela
    log_info "📦 POZIOM 2: Backup tygodniowy"
    
    WEEKLY_BACKUP_NAME="weekly_backup_${DATE}.tar.gz"
    WEEKLY_BACKUP_PATH="$OFFSITE_BACKUP_DIR/$WEEKLY_BACKUP_NAME"
    
    # Pełny backup z kodem
    tar -czf "$WEEKLY_BACKUP_PATH" \
        --exclude='venv' \
        --exclude='__pycache__' \
        --exclude='*.pyc' \
        --exclude='*.log*' \
        --exclude='uploads' \
        --exclude='backups' \
        . \
        2>/dev/null
    
    if verify_backup "$WEEKLY_BACKUP_PATH"; then
        log_info "Backup tygodniowy: $WEEKLY_BACKUP_NAME"
    else
        log_warning "Backup tygodniowy nieudany - kontynuujemy"
    fi
fi

# ===== POZIOM 3: BACKUP MIESIĘCZNY (1. DZIEŃ MIESIĄCA) =====
if [ $(date +%d) -eq 01 ]; then  # Pierwszy dzień miesiąca
    log_info "📦 POZIOM 3: Backup miesięczny"
    
    MONTHLY_BACKUP_NAME="monthly_backup_$(date +"%Y_%m").tar.gz"
    MONTHLY_BACKUP_PATH="$OFFSITE_BACKUP_DIR/$MONTHLY_BACKUP_NAME"
    
    # Archiwalny backup z pełną historią
    tar -czf "$MONTHLY_BACKUP_PATH" \
        --exclude='venv' \
        --exclude='__pycache__' \
        --exclude='*.pyc' \
        . \
        2>/dev/null
    
    if verify_backup "$MONTHLY_BACKUP_PATH"; then
        log_info "Backup miesięczny: $MONTHLY_BACKUP_NAME"
    else
        log_warning "Backup miesięczny nieudany - kontynuujemy"
    fi
fi

# ===== POZIOM 4: BACKUP GOOGLE SHEETS (SYNC) =====
log_info "📊 POZIOM 4: Synchronizacja Google Sheets"

# Eksport bazy do Google Sheets (jako backup)
python3 -c "
import sys
sys.path.append('.')
try:
    from services.google_sheets_exporter import export_all_to_sheets
    result = export_all_to_sheets()
    if result.get('success'):
        print('✅ Sync Google Sheets: OK')
    else:
        print('⚠️ Sync Google Sheets: Błąd -', result.get('error', 'Unknown'))
except Exception as e:
    print('⚠️ Sync Google Sheets: Niedostępny -', str(e))
" 2>/dev/null || log_warning "Google Sheets sync niedostępny"

# ===== CZYSZCZENIE STARYCH BACKUPÓW =====
log_info "🗑️ Czyszczenie starych backupów"

# Usuń backupy lokalne starsze niż 7 dni
find "$LOCAL_BACKUP_DIR" -name "daily_backup_*.tar.gz" -mtime +7 -delete 2>/dev/null || true

# Usuń backupy tygodniowe starsze niż 8 tygodni  
find "$OFFSITE_BACKUP_DIR" -name "weekly_backup_*.tar.gz" -mtime +56 -delete 2>/dev/null || true

# Zachowaj backupy miesięczne na 1 rok
find "$OFFSITE_BACKUP_DIR" -name "monthly_backup_*.tar.gz" -mtime +365 -delete 2>/dev/null || true

# ===== PODSUMOWANIE =====
log_info "📊 PODSUMOWANIE BACKUPÓW:"

# Policz backupy
daily_count=$(find "$LOCAL_BACKUP_DIR" -name "daily_backup_*.tar.gz" 2>/dev/null | wc -l)
weekly_count=$(find "$OFFSITE_BACKUP_DIR" -name "weekly_backup_*.tar.gz" 2>/dev/null | wc -l)  
monthly_count=$(find "$OFFSITE_BACKUP_DIR" -name "monthly_backup_*.tar.gz" 2>/dev/null | wc -l)

echo -e "${BLUE}   📅 Backupy dzienne: $daily_count${NC}"
echo -e "${BLUE}   📅 Backupy tygodniowe: $weekly_count${NC}"
echo -e "${BLUE}   📅 Backupy miesięczne: $monthly_count${NC}"

# Rozmiar wszystkich backupów
total_size=$(du -sh "$BACKUP_BASE_DIR" 2>/dev/null | cut -f1)
echo -e "${BLUE}   💾 Łączny rozmiar: $total_size${NC}"

# ===== HEALTH CHECK =====
log_info "🔍 Health Check - Weryfikacja krytycznych plików"

all_good=true
for file in "${CRITICAL_FILES[@]}"; do
    if [ -f "$file" ]; then
        size=$(du -h "$file" | cut -f1)
        echo -e "${GREEN}   ✅ $file ($size)${NC}"
    else
        echo -e "${RED}   ❌ BRAK: $file${NC}"
        all_good=false
    fi
done

if $all_good; then
    log_info "🎉 BACKUP ZAKOŃCZONY POMYŚLNIE!"
    echo -e "${GREEN}🔐 Wszystkie krytyczne pliki zabezpieczone${NC}"
else
    log_error "⚠️ UWAGA: Niektóre pliki są niedostępne!"
fi

echo -e "${BLUE}📅 Zakończono: $(date +"%H:%M:%S")${NC}"
echo ""
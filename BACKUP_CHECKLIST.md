# 🔐 CHECKLIST - DODAWANIE NOWYCH PLIKÓW DO BACKUPU

**Data utworzenia:** 2025-08-01  
**Cel:** Procedura zabezpieczania nowych plików z danymi

---

## ✅ CHECKLIST DODAWANIA NOWEGO PLIKU

### 📋 **KROK 1: Identyfikacja nowego pliku**
- [ ] Plik zawiera krytyczne dane biznesowe? (TAK/NIE)
- [ ] Plik jest generowany/modyfikowany przez aplikację? (TAK/NIE)  
- [ ] Utrata pliku spowoduje problemy? (TAK/NIE)
- [ ] Nazwa pliku: `_________________`
- [ ] Lokalizacja: `_________________`

### 📁 **KROK 2: Aktualizacja scripts/advanced_backup.sh**
```bash
# Edytuj tablicę CRITICAL_FILES
CRITICAL_FILES=(
    "data/fakturnik.db"                    # Główna baza SQLite
    "data/users.json"                      # Konta użytkowników
    # ... istniejące pliki ...
    "NOWY_PLIK.json"                       # OPIS NOWEGO PLIKU
)
```
- [ ] Dodano nowy plik do tablicy `CRITICAL_FILES`
- [ ] Dodano komentarz opisujący plik

### 🔍 **KROK 3: Aktualizacja scripts/backup_monitor.sh**
```bash
# Edytuj tablicę critical_files w sekcji health check
critical_files=(
    "data/fakturnik.db"
    "data/users.json"
    # ... istniejące pliki ...
    "NOWY_PLIK.json"        # NOWY PLIK
)
```
- [ ] Dodano nowy plik do tablicy `critical_files`

### 🔄 **KROK 4: Aktualizacja scripts/restore_backup.sh**
```bash
# Dodaj sekcję kopiowania w funkcji restore_backup
if [ -f "NOWY_PLIK.json" ]; then
    cp "NOWY_PLIK.json" "$APP_DIR/" && echo -e "${GREEN}   ✅ Nowy plik${NC}"
fi
```
- [ ] Dodano logikę kopiowania nowego pliku
- [ ] Dodano odpowiedni komunikat sukcesu

### 🧪 **KROK 5: Testowanie**
```bash
# Na produkcji uruchom:
/opt/faktury-app/scripts/advanced_backup.sh
/opt/faktury-app/scripts/backup_monitor.sh  
/opt/faktury-app/scripts/restore_backup.sh --test latest_backup.tar.gz
```
- [ ] Backup zawiera nowy plik
- [ ] Monitor wykrywa nowy plik  
- [ ] Test restore przechodzi pomyślnie
- [ ] Sprawdzono logi `/var/log/faktury-backup.log`

### 📝 **KROK 6: Dokumentacja**
- [ ] Zaktualizowano `CLAUDE.md` - sekcja CRITICAL_FILES
- [ ] Dodano opis nowego pliku do dokumentacji
- [ ] Sprawdzono czy plik nie wymaga specjalnego traktowania

### 🚀 **KROK 7: Deploy na produkcję**
```bash
# Wrzuć zaktualizowane skrypty
scp scripts/*.sh root@134.122.80.166:/opt/faktury-app/scripts/
ssh root@134.122.80.166 "chmod +x /opt/faktury-app/scripts/*.sh"
```
- [ ] Zaktualizowane skrypty na produkcji
- [ ] Uprawnienia wykonywania ustawione
- [ ] Uruchomiono test backup na produkcji

---

## 🎯 **PRZYKŁADY TYPOWYCH NOWYCH PLIKÓW:**

### **Pliki systemowe:**
- `settings.json` - Ustawienia aplikacji
- `cache.json` - Cache danych
- `config.json` - Konfiguracja systemu

### **Pliki biznesowe:**
- `invoices_archive.json` - Archiwalne faktury
- `reports_data.json` - Dane raportów
- `billing_history.json` - Historia rozliczeń
- `agent_performance.json` - Wydajność ajentów

### **Pliki bazy danych:**
- `backup.db` - Dodatkowa baza
- `analytics.db` - Baza analityczna
- `logs.db` - Baza logów

---

## 🚨 **KRYTYCZNE OSTRZEŻENIA:**

⚠️ **NIGDY nie dodawaj:**
- Plików tymczasowych (`*.tmp`, `*.temp`)
- Logów aplikacji (`*.log`)
- Plików cache'u Redis/Memcached  
- Plików procesów (`*.pid`)
- Plików lockowych (`*.lock`)

⚠️ **ZAWSZE sprawdź:**
- Czy plik nie zawiera sekretów (API keys, hasła)
- Czy plik nie jest zbyt duży (>100MB = problem z backup)
- Czy plik jest w gitignore (jeśli tak, dodaj do backup)

---

## 📞 **KONTAKT W RAZIE PROBLEMÓW:**
- Sprawdź logi: `/var/log/faktury-backup.log`
- Test monitor: `/opt/faktury-app/scripts/backup_monitor.sh`
- Status backupów: `ls -la /opt/faktury-app/backups/`

**Data ostatniej aktualizacji:** 2025-08-01
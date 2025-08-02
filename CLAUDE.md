# Fakturnik v1.3 - Dokumentacja Projektu

## Server Production
- **IP**: 134.122.80.166
- **User**: root
- **Port**: 22 (SSH)
- **App Path**: /opt/faktury-app
- **Service**: faktury-app.service
- **Status**: ✅ Aktywny z pełną bazą 19 ajentów (2025-07-27)

## Deployment Strategy
```bash
# 1. Backup produkcji (zawsze!)
ssh root@134.122.80.166 "cd /opt/faktury-app && cp system_memory.json system_memory_backup_$(date +%Y%m%d_%H%M%S).json"

# 2. Deploy kod (bez danych)
./deploy-safe.sh

# 3. WYJĄTKOWO: Deploy z danymi (tylko jeśli konieczne)
scp system_memory.json root@134.122.80.166:/opt/faktury-app/

# 4. Restart serwisu
ssh root@134.122.80.166 "systemctl restart faktury-app"

# 5. Weryfikacja
ssh root@134.122.80.166 "cd /opt/faktury-app && grep -c '\"firstName\"' system_memory.json"
```

## OBECNY STAN SYSTEMU (2025-07-28)

### ✅ FUNKCJE DZIAŁAJĄCE W PEŁNI
1. **Upload faktur** - Batch PDF, OCR, AI parsing, duplikaty
2. **Ajenci** - 19 ajentów z business units i room counts 
3. **Bilanse** - Kompletny system miesięcznych bilansów (15.MM-14.MM+1)
4. **Lokale** - Zarządzanie z liczbą sal (room management)
5. **Baza AI** - Universal parser z danymi z produkcji (287 kontrahentów)
6. **Auth system** - Role-based access control
7. **Google Integration** - Sheets, Drive, email notifications
8. **Zaawansowana tabela** - Custom widoki, filtry dat, zapamiętywanie preferencji

### 🏗️ ARCHITEKTURA SYSTEMU
```
/opt/faktury-app/
├── app.py                    # Main Flask app
├── blueprints/               # Modular routes
│   ├── main.py              # Upload, dashboard
│   ├── ajenci.py            # Agent management
│   ├── lokale.py            # Location management (NEW)
│   ├── baza_ai.py           # Universal parser (RESTORED)
│   ├── admin_bilanse.py     # Admin billing dashboard
│   ├── bilanse_indywidualne.py # Individual agent billing
│   └── agent_history.py     # Agent billing history
├── services/                 # Core business logic
│   ├── system_memory.py     # Central data management
│   ├── monthly_balance_calculator.py # Billing engine
│   ├── google_sheets_reader.py # Cost calculation
│   └── universal_parser.py  # AI invoice processing
├── templates/               # Jinja2 templates
└── static/                  # CSS, JS, assets
```

### 📊 DATA STRUCTURE
```json
// system_memory.json - MASTER DATA (19 ajentów)
{
  "business_data": {
    "kategorie": [...],         // Z billing types i multipliers
    "lokale": [...]             // Z room counts (sale)
  },
  "ajenci": [...]               // 19 ajentów z business units
}

// fakturnik.json - AI TRAINING DATA
{
  "nip_XXXXXXX": {             // 287 kontrahentów
    "kontrahent": "...",
    "kategoria": "...",
    "count": 5
  }
}

// monthly_balances.json - CALCULATED BALANCES
// revenue_entries.json - CSV IMPORTS
// agent_invoices.json - GENERATED INVOICES
```

## KLUCZOWE OSIĄGNIĘCIA DZISIEJSZEJ SESJI (2025-07-31)

### 🔧 SIDEBAR & USER MANAGEMENT FIXES
- **Sidebar persistence fix** - opcja "Użytkownicy" nie znika już przy przechodzeniu na inne strony
  - Problem: `tabela_zaawansowana.py` nie przekazywał `permissions` w session
  - Fix: Dodano `'permissions': session.get('permissions', [])` do `get_current_user()`
- **Routing conflicts resolved** - usunięto konflikt między `/users` w app.py i main.py
  - Usunięto duplikującą route w `main.py` blueprint
  - `/users` teraz właściwie wyświetla interface zarządzania użytkownikami
- **UI improvements** - przyciski Google Sheets/Drive ukryte na stronach user management
  - Dodano `{% block header_actions %}` override w `users.html` i `manage_user_form.html`
  - Przycisk "Dodaj użytkownika" przeniesiony do nagłówka z dobrym stylem
  - Usunięto niepotrzebny przycisk "Powrót"

### 🚀 PRODUCTION DEPLOYMENT
- **Safe deploy** - wrzucono poprawki na serwer produkcyjny (134.122.80.166)
- **Code-only transfer** - rsync bez plików danych (zgodnie z zasadami bezpieczeństwa)
- **Service restart** - `systemctl restart faktury-app` wykonany pomyślnie

### 📊 ZAAWANSOWANA TABELA - PEŁNA FUNKCJONALNOŚĆ (2025-07-30)
- **Filtry dat** - działają poprawnie po dacie wystawienia (nie utworzenia)
- **Custom widoki** - tworzenie, zapisywanie, zarządzanie własnymi widokami kolumn
- **USER-SPECIFIC VIEWS** - custom widoki są teraz per-user (localStorage z username prefix)
- **Zapamiętywanie preferencji** - ostatnio użyty widok (standard + custom) zapisuje się w localStorage
- **Dropdown nazwy** - poprawne wyświetlanie nazw custom widoków zamiast "Google Sheets"
- **Typ kosztu fixed** - tylko "Stały" i "Zmienny" zamiast błędnych opcji

### 📋 POPRZEDNIE OSIĄGNIĘCIA (2025-07-27)
- **Lokale management** - zarządzanie salami, CRUD operations
- **Baza AI restoration** - przywrócono interface z 287 kontrahentami
- **19 ajentów** - pełna baza wdrożona na produkcję
- **Technical fixes** - route conflicts, cache issues, auth permissions

## BILLING SYSTEM - KOMPLETNY (2025-07-27)

### BUSINESS LOGIC
- **Okresy**: "15.06.25-14.07.25" format
- **Rozliczenia**: Per business unit (nie per agent)
- **Room proportions**: Na podstawie rzeczywistych room counts
- **Billing modes**: Separate/consolidated per agent
- **Google Sheets**: Obowiązkowe dla cost calculation

### KOMPONENTY
1. **Admin Dashboard** (`/admin-bilanse`) - przegląd wszystkich ajentów
2. **Individual View** (`/bilanse-indywidualne`) - dropdown ajentów  
3. **Agent History** (`/agent-history/<id>`) - pełna historia z paginacją
4. **Period Modals** - Poprzedni/Aktualny okres z breakdown
5. **Manual Corrections** - ręczne poprawki bilansów

### TOOLTIPS & UI
- **Compact table** - 7 kolumn jak w excelu Aleksandry
- **CSS tooltips** - hover breakdown bez JavaScript
- **Period navigation** - Poprzedni|Aktualny|Następny buttons
- **Action icons** - 📈📅📋✏️ per agent

## DEPLOYMENT DATA STRATEGY

### 🔒 KRYTYCZNA ZASADA BEZPIECZEŃSTWA
⚠️ **PRODUKCJA = ŹRÓDŁO PRAWDY** dla danych
🛡️ **NIGDY nie kopiuj danych z LOKALA na PRODUKCJĘ**

### 📁 PLIKI DANYCH (NIGDY nie deploy na prod)
- `data/fakturnik.db` - baza faktury SQLite
- `system_memory.json` - kategorie, ajenci, lokale
- `data/users.json` - konta użytkowników  
- `data/monthly_balances.json` - bilanse miesięczne
- `data/revenue_entries.json` - wpisy przychodów
- Wszystkie pliki w folderze `/data/`

## 🔐 ZAAWANSOWANY SYSTEM BACKUPÓW (2025-08-01)

### 📋 KRYTYCZNE PLIKI DO BACKUPU
**❗ UWAGA: Przy dodawaniu nowych plików z danymi, ZAWSZE dodaj je do tej listy:**

```bash
# Lista w scripts/advanced_backup.sh - CRITICAL_FILES array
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
    # 🔄 DODAJ TUTAJ NOWE PLIKI Z DANYMI
)
```

### 🛠️ PROCEDURA DODAWANIA NOWYCH PLIKÓW:
1. **Dodaj do `CRITICAL_FILES`** w `scripts/advanced_backup.sh`
2. **Dodaj do health check** w `scripts/backup_monitor.sh` (sekcja `critical_files`)
3. **Dodaj do restore logic** w `scripts/restore_backup.sh` (sekcja kopiowania)
4. **Przetestuj backup/restore** nowego pliku
5. **Zaktualizuj dokumentację** w CLAUDE.md

### 📊 WIELOPOZIOMOWE BACKUPY:
- **POZIOM 1 - Codzienny (02:00)** - Krytyczne pliki (7 dni przechowywania)
- **POZIOM 2 - Tygodniowy (niedziela)** - Pełny backup z kodem (8 tygodni)  
- **POZIOM 3 - Miesięczny (1. dzień)** - Archiwalny backup (1 rok)
- **POZIOM 4 - Google Sheets** - Synchronizacja online

### ⏰ HARMONOGRAM MONITOROWANIA:
- **02:00** - Automatyczny backup (`advanced_backup.sh`)
- **08:00** - Monitor poranny (`backup_monitor.sh`)
- **20:00** - Monitor wieczorny (`backup_monitor.sh`)

### 🚨 ALERTY I MONITORING:
- Weryfikacja integralności archiwów (tar test)
- Sprawdzanie aktualności (max 1 dzień)
- Health check wszystkich krytycznych plików
- Status logowany do `/var/log/faktury-backup.log` i `/var/log/faktury-monitor.log`

### 📂 STRUKTURA BACKUPÓW:
```
/opt/faktury-app/backups/
├── local/          # Backupy dzienne (7 dni)
├── offsite/        # Backupy tygodniowe/miesięczne  
└── google/         # Sync Google Sheets
```

### 🔄 PROCEDURA PRZYWRACANIA:
```bash
# Lista dostępnych backupów
/opt/faktury-app/scripts/restore_backup.sh --list

# Interaktywne przywracanie
/opt/faktury-app/scripts/restore_backup.sh --interactive

# Test backupu przed przywróceniem
/opt/faktury-app/scripts/restore_backup.sh --test backup_file.tar.gz
```

### 💻 KIERUNEK PRZEPŁYWU DANYCH
```
PRODUKCJA → LOKAL    ✅ Bezpieczne (sync do testów)
LOKAL → PRODUKCJA    ❌ ZABRONIONE (ryzyko nadpisania)
```

### STANDARDOWY WORKFLOW
1. **Deploy tylko kod** (`./deploy-safe.sh`) - pliki .py, .html, .css
2. **Backup danych** przed każdą zmianą na prod
3. **Sync dane z prod** jeśli potrzeba testów lokalnie
4. **Verify** działanie bez ryzyka dla danych

### BEZPIECZNE DEPLOY COMMANDS
```bash
# ✅ BEZPIECZNE - tylko kod
./deploy-safe.sh
rsync --exclude='*.json' --exclude='data/' ...

# ❌ NIEBEZPIECZNE - z danymi  
scp system_memory.json root@134.122.80.166:/opt/faktury-app/
scp -r data/ root@134.122.80.166:/opt/faktury-app/
```

### HISTORYCZNE WYJĄTKI (uzasadnione)
- **2025-07-27**: Deploy pełnej bazy 19 ajentów (jednorazowo, z backup)

## BRAND COLORS & DESIGN
- **Primary Green**: #AFD117 (main actions, brand elements)
- **Dark Green**: #143134 (headers, sidebar, dark elements)
- **Success**: #28a745, **Warning**: #ffc107, **Danger**: #dc3545
- **Font**: TransformaSans Variable (wszystkie elementy)

## LOCAL DEVELOPMENT
- **Port**: 5007 (conflicts on 5004, 5006)
- **Debug**: Flask debug mode enabled
- **Working Dir**: `/Users/mafinus/Documents/fakturnik-v1.3-working-sidebar-20250725-093830`

## NEXT PRIORITIES

### 🔥 HIGH PRIORITY
1. **Naprawić system logowania** - główna strona bypassa auth, wymuszać login
2. **Statystyki dla ajentów** - średni przychód na salę, breakdown kosztów, trendy miesięczne
3. **Dashboard ajenta** - personalizowane widoki z kluczowymi metrykami
4. **Import liczby sal** z tabeli Excel/CSV do systemu Lokale
5. **Rozszerzyć dane lokali** o kontakty właściciela/administracji
6. **System przypomnień email** (16/18/20 dnia miesiąca)

### 📊 MEDIUM PRIORITY
1. **Folder wrzutowy** - system monitoruje folder, auto-parsuje faktury, czeka na usera z gotowym edytorem
   - Watchdog na folderze `/opt/faktury-app/dropzone/`
   - Auto-OCR + AI parsing nowych plików
   - Notification + pre-filled editor dla usera
   - Status: "Oczekuje na weryfikację"

2. **Mobilna apka paragony** - webowa aplikacja do fotografowania paragonów bezpośrednio z telefonu
   - PWA z camera API
   - Endpoint `/mobile-upload` z kompresją zdjęć
   - Auto-rotation, crop, enhance
   - Bezpośrednie przesłanie do systemu

3. **KPI system dla ajentów** - kluczowe wskaźniki wydajności
   - Przychód na m² sal
   - Koszty jako % przychodów
   - Porównania YoY, MoM
   - Benchmarking względem innych ajentów

4. **Raporty miesięczne** - automatyczne generowanie PDF z podsumowaniami
   - Breakdown kosztów vs przychody
   - Wykresy trendów
   - Rekomendacje optymalizacji

5. **Podstrona szczegółów okresu** z pełnym breakdown
6. **System alertów** o brakujących kosztach (wzorce historyczne)
7. **Batch upload** faktur z folderu + email notifications
8. **Refactor** - podzielić duże pliki na moduły

### 🎨 LOW PRIORITY
1. **Dwupoziomowe menu** dla sidebara
2. **Import danych historycznych** do systemu

## KNOWN ISSUES & SOLUTIONS

### Cache Issues
- **Problem**: System memory singleton cache
- **Solution**: `pkill -f python && python3 app.py` (full restart)

### Route Conflicts  
- **Problem**: Multiple blueprints same route
- **Solution**: Disable conflicting routes, use dedicated blueprints

### Auth Blocking
- **Problem**: API endpoints require auth
- **Solution**: Add paths to auth exceptions in `app.py`

## VERSION HISTORY
- **v1.0**: Podstawowy upload i AI parsing
- **v1.1**: Google integration + batch processing  
- **v1.2**: Modular architecture + blueprints
- **v1.3**: Billing system + Lokale management + Baza AI (2025-07-27)

---
**Last Updated**: 2025-07-31 23:59
**Status**: ✅ Production Ready - 19 ajentów, pełny billing system, naprawiony sidebar i user management
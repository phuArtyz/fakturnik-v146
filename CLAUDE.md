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

## KLUCZOWE OSIĄGNIĘCIA DZISIEJSZEJ SESJI (2025-07-28)

### 📊 ZAAWANSOWANA TABELA - PEŁNA FUNKCJONALNOŚĆ
- **Filtry dat** - działają poprawnie po dacie wystawienia (nie utworzenia)
- **Custom widoki** - tworzenie, zapisywanie, zarządzanie własnymi widokami kolumn
- **Zapamiętywanie preferencji** - ostatnio użyty widok (standard + custom) zapisuje się w localStorage
- **Dropdown nazwy** - poprawne wyświetlanie nazw custom widoków zamiast "Google Sheets"
- **Typ kosztu fixed** - tylko "Stały" i "Zmienny" zamiast błędnych opcji

### 🔧 TECHNICAL DEEP DIVE
- **Period filters debugging** - naprawiono event listeners i funkcje setPeriod/applyDateFilter
- **Custom views mechanism** - przepisano z ukrywania kolumn na prawdziwe presety
- **localStorage integration** - pełne zarządzanie preferencjami użytkownika  
- **Timing issues fixed** - rozwiązano problemy z kolejnością ładowania dropdown opcji
- **Data source correction** - naprawiono system_memory.json dla typu kosztu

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

### KRYTYCZNA ZASADA
⚠️ **PRODUKCJA = ŹRÓDŁO PRAWDY** dla danych

### STANDARDOWY WORKFLOW
1. Deploy kod (bez JSON) → 2. Sync dane z prod → 3. Verify

### WYJĄTEK DZISIEJSZY (2025-07-27)
```bash
# Backup created: system_memory_backup_20250727_234716.json
# Full 19 agents deployed to production
# Service restarted successfully
```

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
**Last Updated**: 2025-07-28 00:05
**Status**: ✅ Production Ready - 19 ajentów, pełny billing system, zaawansowana tabela
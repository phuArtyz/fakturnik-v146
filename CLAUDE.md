# CLAUDE.md - Fakturnik Development Notes

## 🇵🇱 JĘZYK KOMUNIKACJI
**ZAWSZE UŻYWAJ POLSKIEGO JĘZYKA** w komunikacji z użytkownikiem:
- Wszystkie odpowiedzi po polsku
- Komentarze w kodzie po polsku (gdzie to ma sens)
- Dokumentacja po polsku
- Komunikaty błędów i logów mogą być po angielsku (standard programistyczny)

## 🔐 PRODUCTION SERVER ACCESS & CONFIG

### SSH Access
- **Server IP:** 134.122.80.166
- **User:** root
- **Access:** ssh root@134.122.80.166

## 📦 GITHUB REPOSITORY
- **Repository:** https://github.com/phuArtyz/fakturnik-v146
- **Owner:** phuArtyz
- **Email:** phuartyz@gmail.com
- **Token:** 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
- **Status:** Created 2025-08-20, ready for auto-deploy setup

### Production URLs
- **HTTPS:** https://fakturnik.artyz.pl/ (primary)
- **HTTP:** http://134.122.80.166/ (backup/direct)
- **App Port:** 5032 (internal Flask app)
- **Nginx:** Proxy from :80/:443 to :5032

### Server Paths
- **App Directory:** /opt/faktury-app/
- **Config Files:** /opt/ (google-credentials.json, system_memory.json, etc.)
- **Database:** /opt/faktury-app/data/fakturnik.db
- **Nginx Config:** /etc/nginx/sites-enabled/faktury

### Critical Files Locations
- **Google Credentials:** /opt/faktury-app/google-credentials.json
- **System Memory:** /opt/faktury-app/system_memory.json  
- **Environment:** /opt/faktury-app/.env
- **Database:** /opt/faktury-app/data/fakturnik.db
- **Users:** /opt/faktury-app/data/users.json

### Production Commands
```bash
# Start app
cd /opt/faktury-app && nohup python3 app.py > production.log 2>&1 &

# Check status
ps aux | grep python3 | grep app.py
netstat -tulpn | grep 5032

# View logs
tail -f /opt/faktury-app/production.log

# Restart nginx
systemctl reload nginx
```

### Local Development Setup
- **Working Directory:** /Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean
- **Local Development:** PORT=5032 python3 app.py (port 5032)
- **Local Test:** PORT=5050 python3 app.py (port 5050) - **AKTYWNY**
- **Dropzone Test:** http://localhost:5050/dropzone - **DZIAŁA**

## 🚨 OBOWIĄZUJĄCA PROCEDURA DEVELOPMENT - ZAWSZE!

### 1. 💻 Local Development First
```bash
cd "/Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean"
# Edytuj, testuj lokalnie na PORT=5032 lub PORT=5033
PORT=5033 python3 app.py
```

### 2. 📝 Git Commit (ZAWSZE przed deploy)
```bash
git add .
git commit -m "v1.45.X: Opis zmian

🤖 Generated with [Claude Code](https://claude.ai/code)

Co-Authored-By: Claude <noreply@anthropic.com>"
```

### 3. ✅ User Approval Required
- **NIGDY nie wgrywaj na serwer bez akceptacji!**
- Pokaż zmiany, poproś o zgodę
- Dopiero po "OK" rób deploy

### 4. 🚀 Deploy to Production  
```bash
# Tylko po akceptacji!
# ⚠️ KRYTYCZNE: Wykluczamy WSZYSTKIE bazy danych - są edytowane na produkcji!
rsync -avz --exclude '__pycache__' --exclude '*.pyc' --exclude '.git' --exclude 'data/' --exclude '*.json' --exclude '*.db' . root@134.122.80.166:/opt/faktury-app/
ssh root@134.122.80.166 "cd /opt/faktury-app && pkill -f python3 && nohup python3 app.py > production.log 2>&1 &"
```

### 🚨 OCHRONA BAZ DANYCH - NAJWYŻSZY PRIORYTET!
**❌ NIGDY NIE KOPIUJ - KOMPLETNA LISTA:**
- `fakturnik.db` - **GŁÓWNA BAZA** (faktury + lokale + ajenci + podmioty - WSZYSTKO w jednej bazie!)
- `system_memory.json` - kategorie i konfiguracja systemu
- `fakturnik.json` - baza AI kontrahentów  
- `kontrahenci_baza.json` - rozszerzona baza kontrahentów
- `parser_memory.json` - pamięć parsera AI
- `parser_learning.json` - uczenie parsera  
- `dropzone_config.json` - konfiguracja dropzone
- `currency_cache.json` - cache walut
- `google-credentials.json` - poświadczenia Google
- `users.json` - baza użytkowników (jeśli istnieje)
- `data/` - katalog z backupami baz
- `*.db` - wszystkie bazy SQLite
- `*.json` - wszystkie pliki konfiguracyjne z danymi

**✅ KOPIUJ TYLKO KOD:**
- `.py` - kod Python
- `.html` - szablony 
- `.css/.js` - statyczne pliki
- `.md` - dokumentacja

### 5. 🔄 Rollback Ready
- Każdy commit = punkt powrotu
- Backup przed każdym większym deploy
- Zawsze możliwość `git reset --hard HEAD~1`

**⚠️ NIGDY nie edytuj bezpośrednio na serwerze!**
**⚠️ ZAWSZE commit przed deploy!**

### 🎯 OBECNY STAN (v1.46.03 - 2025-08-17)
- ✅ **DROPZONE WORKFLOW DZIAŁAJĄCY** - Auto_dropzone przetworzyło 9 plików
- ✅ **MIESIĘCZNE FAKTURY NAPRAWIONE** - Case Koźlik rozwiązany (60% confidence)
- ✅ **SYSTEM DUPLIKATÓW KOMPLETNY** - Re-check po edycji z nową logiką
- ✅ **NUMERY KONT EDYTOWALNE** - W tabeli kosztowej działają
- ✅ **DEPLOYED NA SERWER** - v1.46.03 wdrożony na https://fakturnik.artyz.pl/
- 🎯 **LOKALNIE TESTOWANE** - http://localhost:5050/dropzone działa
- 📝 **DOKUMENTACJA KOMPLETNA** - Wszystkie krytyczne rozwiązania udokumentowane

### Backup Location (Local)
- **Backup File:** /Users/mafinus/Documents/Fakturnik/PRZED_WGRANIEM_V145_20250814_140454.tar.gz
- **Archive:** /Users/mafinus/Documents/Fakturnik/PRODUCTION_ARCHIVE_20250814/

## 🚨 KRYTYCZNE ROZWIĄZANIA - NIE ZMIENIAĆ!

### SYSTEM POMOCY - HELP MODALS (v1.46.01)
**⚠️ WAŻNE**: Zunifikowany system pomocy z reużywalnymi komponentami

#### Architektura Help System
- **Lokalizacja**: Każda strona ma własny help modal w template
- **Styling**: Brandowe kolory (#AFD117, #143134), spójny z dropzone
- **Trigger**: Ikona `<i class="fas fa-info-circle help-icon">` w header
- **Modal ID**: `#helpModal` - standardowe ID dla każdej strony

#### Implementacja Pattern
```html
<!-- W header strony -->
<i class="fas fa-info-circle help-icon" onclick="showHelpModal()" title="Instrukcja"></i>

<!-- Modal na końcu body -->
<div class="modal fade" id="helpModal" tabindex="-1">
  <!-- Zawartość help -->
</div>

<!-- JavaScript -->
function showHelpModal() {
    const helpModal = new bootstrap.Modal(document.getElementById('helpModal'));
    helpModal.show();
}
```

#### Sekcje Help Content
1. **Import/Upload** - jak używać funkcji (zielona ikona)
2. **Problemy** - co robić gdy błędy (żółta ikona) 
3. **Zapisywanie** - proces zapisu (niebieska ikona)
4. **Cofanie/Historia** - przyszłe funkcje (szara ikona)

#### Styling Guidelines
- **Icon**: 14px, hover scale(1.1), transition 0.2s
- **Modal**: modal-lg, ciemny header #143134
- **Sekcje**: h6 14px, ul 13px, ikony kolorowe
- **Font**: TransformaSans wszędzie

#### Obecne Implementacje
- ✅ **Przychody Import CSV**: `/templates/przychody/import_csv_new_ui.html`
- 📝 **TODO**: Dropzone, Tabela, Ajenci, Bilanse

**⚠️ PRZY DODAWANIU NOWYCH HELP: Kopiuj pattern z Przychody!**

### ZUNIFIKOWANY SYSTEM MODALI DODAWANIA PODMIOTÓW (v1.45.24)
**⚠️ WAŻNE**: System ma teraz jeden zjednoczony modal dodawania/edycji podmiotów używany w:

#### Lokalizacje Modali
1. **Dashboard Ajenta**: `/templates/ajenci/dashboard.html` 
   - Modal dodawania: `#addUnitModal`
   - Modal edycji: `#editUnitModal`
2. **Przychody CSV**: `/templates/przychody/import_csv_new_ui.html`
   - Modal przypisania: `#csvAssignmentModal`

#### Zunifikowane Funkcje
- **JavaScript**: `showRoomAvailability(lokalName, prefix)` - obsługuje oba miejsca
- **Styling**: Font 13px, kompaktowy layout, spójny z tabelami
- **Pola**: CSV ID, Nazwa, NIP (opcjonalnie), Lokal + liczba sal, Adres (ulica, kod, miasto)

#### Kluczowe Zmiany (v1.45.24)
- ✅ **NIP nie wymagany** - usunięto `required` z pola NIP
- ✅ **Automatyczne sale** - po wyborze lokalu pokazuje dostępne sale  
- ✅ **Kompaktowy layout** - pola w 2 kolumnach, font 13px jak w tabeli
- ✅ **Spójny styling** - header 16px, content 13px, podpowiedzi 12px
- ✅ **Responsive design** - 2-kolumnowy layout dla desktop

#### Struktura Bazy Danych
```sql
ALTER TABLE business_units ADD COLUMN ulica TEXT DEFAULT '';
ALTER TABLE business_units ADD COLUMN kod_pocztowy TEXT DEFAULT '';  
ALTER TABLE business_units ADD COLUMN miasto TEXT DEFAULT '';
```

#### API Endpoints
- `GET /api/ajenci/<agent_id>/business-units/<unit_id>` - szczegóły podmiotu
- `PUT /api/ajenci/<agent_id>/business-units/<unit_id>` - aktualizacja z adresem
- `GET /api/filter-options/lokale` - lista lokali z liczbą sal

**⚠️ PRZY ZMIANACH MODALI PAMIĘTAJ O OBUDWU LOKALIZACJACH!**

## 📋 TODO Management

**Od v1.46+ używamy TODO.md do zarządzania zadań:**
- **Plik**: `TODO.md` - lista tylko pending zadań
- **Aktualizacja**: Claude automatycznie aktualizuje TODO.md na bieżąco
- **Organizacja**: Zadania pogrupowane tematycznie (System Lokali, Bilanse, Panel Ajentów, etc.)
- **Format**: Markdown checklist z emoji kategoriami

⚠️ **PAMIĘTAJ**: Zawsze aktualizuj TODO.md po zmianie zadań!

## 👥 USER vs AJENT - WAŻNE ROZRÓŻNIENIE!

**USER** = Pracownik centrali:
- Dodaje faktury do systemu
- Używa statystyk i raportów
- Widzi dane wszystkich ajentów
- Ma pełny dostęp do systemu

**AJENT** = Agent nieruchomości:
- Będzie miał własny panel (TODO)
- Widzi tylko swoje rozliczenia
- Dostęp tylko do swoich statystyk
- Ograniczone uprawnienia

## Version History

### v1.46.05 (2025-08-18) - KOMPLETNY SYSTEM GENEROWANIA BILANSÓW! 💰🎯
- ✅ **BILLINGSERVICEV2 GOTOWY** - Pełna logika okresów, mnożników, kalkulacji
- ✅ **AUTOMATYCZNE BILANSE** - Cron job 20. dnia miesiąca o 9:00 AM
- ✅ **RĘCZNE PRZELICZANIE** - Przyciski "Odśwież" i "Przelicz bilanse" w dashboard ajenta
- ✅ **API ENDPOINT** - /api/ajenci/<agent_id>/bilanse/generate z autoryzacją
- ✅ **SYSTEM PRZYPOMNIEŃ** - Wykrywanie agentów bez przychodów, raporty JSON
- ✅ **DEPLOYED NA PRODUKCJĘ** - Wszystkie komponenty wgrane i działające
- 🎯 **KOMPONENTY**: generate_monthly_balances.py, send_revenue_reminders.py, setup_monthly_cron.sh
- 📊 **TESTOWANIE**: 17 agentów bez przychodów wykrytych, system przypomnień działa

### v1.46.04 (2025-08-18) - NAPRAWIONO MAPOWANIE TYPÓW DOKUMENTÓW I STATUSÓW! 🔧✅
- ✅ **MAPOWANIE TYPÓW DOKUMENTÓW** - "Zaliczka" → "Faktura zaliczkowa" w dropdownach
- ✅ **MAPOWANIE STATUSÓW PŁATNOŚCI** - "oplacony" → "Opłacona" w dropdownach  
- ✅ **POPRAWIONY KLASYFIKATOR ZALICZEK** - Usunięto "przedpłata" z keywords (błędna klasyfikacja)
- ✅ **ZROZUMIENIE PROBLEMU** - "Przedpłata" jako sposób zapłaty ≠ "zaliczka" jako typ dokumentu
- ✅ **API RESPONSE MAPPING** - Dodano _map_payment_status() i type_mapping w editor.py
- 🎯 **USER FEEDBACK**: "tak, mógł uznać przedplata jako zaliczka ale to nie jest tożsame"
- 📝 **SYSTEM DZIAŁA**: Teraz pola w edytorze pokazują poprawne wartości z mapowaniem

### v1.46.03 (2025-08-17) - DROPZONE WORKFLOW NAPRAWIONY + SYSTEM DUPLIKATÓW KOMPLETNY! 🚀🎯
- ✅ **DROPZONE WORKFLOW DZIAŁAJĄCY** - Auto_dropzone przetworzyło 9 plików INBOX → PROCESSING
- ✅ **MIESIĘCZNE FAKTURY CYKLICZNE** - Naprawiono case Koźlik: "7/07/2025" vs "7/08/2025"
- ✅ **INTELIGENTNE WYKRYWANIE DUPLIKATÓW** - Dodano _detect_monthly_invoice_pattern() z 3 wzorcami:
  - Pattern 1: "X/MM/YYYY" (główny case Koźlik)
  - Pattern 2: "MMYYYY-X" (alternatywny format)
  - Pattern 3: Sekwencyjne numery (123 → 124)
- ✅ **POPRAWIONA LOGIKA SCORINGU** - Miesięczne faktury: confidence 100% → 60% (nie duplikaty)
- ✅ **RE-CHECK PO EDYCJI** - check_duplicates_manual_edit() używa nowe wykrywanie
- ✅ **NUMER FAKTURY NAJWAŻNIEJSZY** - zgodnie z user feedback
- 🎯 **WORKFLOW KOMPLETNY**: INBOX → PROCESSING → EDITING → TABLE
- 📊 **STATYSTYKI**: inbox 9→4, processing 0→5, test Koźlik: 60% confidence ✅
- 🔧 **SERENA ANALIZA**: Pełna diagnoza dropzone workflow z root cause analysis

### v1.46.02 (2025-08-17) - NAPRAWIONO SYSTEM WYKRYWANIA DUPLIKATÓW DLA MIESIĘCZNYCH FAKTUR
- ✅ **PROBLEM ROZWIĄZANY** - Faktury Koźlik '7/07/2025' vs '7/08/2025' (ten sam kontrahent + kwota)
- ✅ **INTELIGENTNE WYKRYWANIE** - Dodano _detect_monthly_invoice_pattern() 
- ✅ **LOGIKA SCORINGU** - Miesięczne faktury: KARA -0.4 (zamiast -0.2)
- ✅ **TESTOWANE** - Test case Koźlik: 60% confidence (nie duplikat)

### v1.46.0 (2025-08-17) - NAPRAWA API LOKALIZACJI + ROZWIĄZANIE PROBLEMU USUWANIA AJENTÓW! 🔧🎯
- ✅ **API LOKALIZACJI NAPRAWIONY** - Endpoint /api/filter-options/lokale zwraca sale_male, sale_duze, sale_total
- ✅ **PROBLEM USUWANIA AJENTÓW ROZWIĄZANY** - Zidentyfikowano prawdziwą przyczynę (session timeout w przeglądarce)
- ✅ **BACKEND DELETE API DZIAŁA W 100%** - Przetestowano z prawdziwymi agentami, soft delete poprawny
- ✅ **DODANO NARZĘDZIA DEBUGOWANIA** - test_delete_auth.py i test_delete_real_agent.py
- ✅ **PEŁNA ANALIZA SYSTEMU** - Wszystkie komponenty (baza, API, JavaScript) działają poprawnie
- 🎯 **ROZWIĄZANIE**: Problem to expired session - odświeżenie strony i ponowne logowanie
- 📝 **DOKUMENTACJA**: Zaktualizowano CLAUDE.md z pełną analizą problemu

### v1.46.01 (2025-08-16) - NOWA STRUKTURA BILANSÓW + TODO.md! 📊📋
- ✅ **BILANSE DETAIL REDESIGN** - Podmioty jako główne wiersze z rozwijalnymi szczegółami
- ✅ **KATEGORIA + PRZEDMIOT** - Pełna struktura kosztów z przedmiotem w mniejszej czcionce
- ✅ **EXPANDABLE DETAILS** - Szczegóły przychodów i kosztów po kliknięciu
- ✅ **CATEGORY UPDATE** - Zmiana "Czynsz franczyza" → "Czynsz za lokal" (34 faktury)
- ✅ **PRODUCTION SCRIPT** - Gotowy skrypt `update_category_names_production.py`
- ✅ **TODO.md SYSTEM** - Nowy system zarządzania zadań w pliku TODO.md
- ✅ **USER vs AJENT** - Jasne rozróżnienie ról w dokumentacji
- 🎯 **STRUKTURA**: Główne wiersze (podmiot/lokalizacja/sumy) + rozwijane breakdown
- 🎯 **READY FOR**: Separate/combined billing modes, panel ajentów

### v1.45.25 (2025-08-16) - FUNKCJA VIEW PODMIOTÓW + KOMUNIKACJA PL! 👁️🇵🇱
- ✅ **FUNKCJA VIEW PODMIOTÓW** - Przycisk "oko" teraz działa, wykorzystuje modal edycji w trybie read-only
- ✅ **SMART MODAL REUSE** - Bez osobnego template, wszystkie pola disabled + zmiana tytułu na "Szczegóły podmiotu"
- ✅ **AUTO-RESET** - Modal automatycznie wraca do trybu edycji po zamknięciu
- ✅ **KOMUNIKACJA PL** - Dodano instrukcję używania polskiego języka w komunikacji
- 🎯 **USER FEEDBACK**: "czy widok podmiotu tez od razu dodasz?" - ZREALIZOWANE
- 💡 **EFFICIENT APPROACH**: Reużycie edit modal zamiast tworzenia osobnego template (podmioty to proste dane)

### v1.45.24 (2025-08-16) - ZUNIFIKOWANY SYSTEM MODALI + BUSINESS UNIT ENHANCEMENT! 🏢✨
- ✅ **ZUNIFIKOWANE MODALY** - Jeden spójny system dodawania podmiotów w ajenci + przychody
- ✅ **KOMPAKTOWY DESIGN** - Font 13px, 2-kolumnowy layout, spójny z tabelami  
- ✅ **NIP OPCJONALNY** - Usunięto wymaganie NIP przy dodawaniu podmiotów
- ✅ **AUTOMATYCZNE SALE** - Po wyborze lokalu pokazuje dostępne sale z API
- ✅ **ROZSZERZONE ADRESY** - Dodano ulica, kod_pocztowy, miasto do bazy danych
- ✅ **NAPRAWIONE ID MATCHING** - Konsystentne używanie UUID w data-unit-id i onclick
- ✅ **PEŁNE CRUD PODMIOTY** - GET/PUT endpoints dla szczegółów business units
- ✅ **RESPONSIVE LAYOUT** - Elastyczny design modali z Bootstrap grid
- 🎯 **USER FEEDBACK APPLIED**: "NIP nie wymagany", "liczba sal dostępnych", "jeden modal w obu miejscach"

### v1.45.23 (2025-08-15) - SYSTEM SZABLONÓW NADRZĘDNYCH AJENCI + SEQUENTIAL THINKING! 🎯🧠
- ✅ **AGENT DASHBOARD BASE TEMPLATE SYSTEM** - Kompletny system nadrzędnych szablonów dla ajentów
- ✅ **SEQUENTIAL THINKING APPROACH** - Inteligentna analiza i podział komponentów dashboard
- ✅ **TEMPLATE INHERITANCE** - Jinja2 `{% extends %}` i elastyczne bloki do customizacji
- ✅ **BASE TEMPLATE CREATED** - `templates/ajenci/base_dashboard.html` - główny szablon
- ✅ **DASHBOARD REFACTORED** - `templates/ajenci/dashboard.html` teraz dziedziczy po base
- ✅ **FLEXIBLE BLOCK SYSTEM** - 8 bloków: page_title, extra_head, page_header, breadcrumbs, main_content, sidebar_stats, modals, extra_scripts
- ✅ **UI CONSISTENCY PRESERVED** - TransformaSans, #AFD117, UI_TABLE_STYLING_GUIDE.md
- ✅ **STANDARD HEADER IMPLEMENTED** - Ciemny header #143134 zamiast zielonego gradient (feedback user)
- ✅ **SIDEBAR INTEGRATION** - Pełna integracja z `includes/sidebar.html`
- ✅ **DRY PRINCIPLE** - Zero duplikacji kodu, jedna zmiana = wszystkie dashboardy
- ✅ **FUTURE READY** - Gotowy na dodanie bilansów i innych modułów
- 🎯 **USER REQUEST FULFILLED** - "jeden nadrzedny template dla widoku ajenta bo jak bedziemy cos zmieniac bo bedzie mialo wplyw na wszystkich ajentow"

### v1.45.22 (2025-08-15) - FETCH ERROR + BAZA AI STYLING + SERVER 502 FIXED! ✅🔧🎨🚀
- ✅ **FETCH ERROR FIXED** - Naprawiono błąd "Failed to execute 'fetch' on 'Window': Illegal invocation"
- ✅ **ROOT CAUSE** - Brak proper context binding w enhanced-save-integration.js
- ✅ **SOLUTION** - Dodano .call(window) do wszystkich originalFetch wywołań
- ✅ **BAZA AI STYLING KOMPLETNE** - Wszystkie problemy ze stylistyką naprawione:
  - 🎯 Czarna czcionka TransformaSans wszędzie (13px w tabeli)
  - 🎯 Usunięto szare alternating rows (table-striped)
  - 🎯 Przyciski jak w innych tabelach (btn-outline-secondary zamiast primary)
  - 🎯 Nagłówki 14px, zawartość 13px - konsystentne z resztą systemu
- ✅ **PRODUCTION 502 FIXED** - Server restart, teraz działa prawidłowo (HTTP 302)
- 🐛 **NOWE BUGI ZGŁOSZONE**:
  - Przetworzona faktura nie przechodzi z processing → processed folder
  - Google Sheets: brak daty dodania przy wrzucaniu faktury
  - Tabela kosztowa: weryfikacja nie działa, możliwe więcej opcji nie działa
- 🚀 **UX FEATURE IDEA** - Modal w narożniku po sprawdzeniu duplikatów (non-blocking workflow)

### v1.45.21 (2025-08-15) - KALKULATOR NAPRAWIONY! DZIAŁA! ✅🧮
- ✅ **KALKULATOR DZIAŁA** - Przeniesiono kod do editor_corrected_side.html (właściwy template)
- ✅ **SMART CALCULATION** - Netto + VAT = Brutto (i na odwrót)
- ✅ **RESPONSYWNY** - Event listenery na input/change dla live calculation  
- ✅ **DEBUG READY** - Console.log dla monitorowania działania
- ✅ **PROBLEM ROZWIĄZANY** - System używał editor_corrected_side.html, nie editor.html
- 🎯 **TESTOWANE I POTWIERDZONE** - Użytkownik potwierdził: "ok działa"

### v1.45.20 (2025-08-15) - PEŁNA PALETA KOLORÓW MARKI + ELEGANCKI MODAL! 🎨
- ✅ **PEŁNA PALETA MARKI** - Dodano purple (#9995FA, #6563E3) i pink (#F4C1E9) 
- ✅ **CMYK VARIANTS** - Alternative kolory dla gradientów (#A9C81E, #153235)
- ✅ **ELEGANCKA STYLISTYKA** - Mniejsze czcionki jak dropzone screenshot (16px header, 12px body)
- ✅ **KOMPAKTOWY DESIGN** - Zmniejszone padding (20px), ikony (16px), odstępy
- ✅ **KONSYSTENTNY FONT** - TransformaSans wszędzie w modal
- ✅ **ZAPISANO W UI_DESIGN_SYSTEM.md** - Pełna dokumentacja + reguły elegancji

### v1.45.19 (2025-08-15) - ELEGANCKI SAVE MODAL + KALKULATOR DEBUG! 🎯
- ✅ **ELEGANCKI SAVE MODAL** - Zastąpiono browser confirm() profesjonalnym modalem z progress barem
- ✅ **PROGRESS TRACKING** - 4 kroki: Local DB → Google Sheets → Google Drive → Saldeo
- ✅ **DROPZONE STYLING** - Modal używa kolory #AFD117 i elegancką stylistykę
- ✅ **KALKULATOR DEBUG** - Dodano console.log i smart logic z editedField
- ✅ **TEST INTERFACE** - /save-modal-test do testowania wszystkich scenariuszy
- 📝 **TESTOWANIE** - Kalkulator tylko lokalnie, modal gotowy do produkcji

### v1.45.18 (2025-08-15) - PRZYWRÓCONO INTELIGENTNY KALKULATOR! 🧮
- ✅ **KALKULATOR BRUTTO/NETTO/VAT** - Podpięto handleAmountCalculation do pól edytora
- ✅ **SMART CALCULATION** - VAT + netto = brutto (i na odwrót automatycznie)
- ✅ **RESPONSYWNY** - Event listenery na 'input' i 'change' dla live calculation
- ✅ **WYKORZYSTUJE ISTNIEJĄCĄ LOGIKĘ** - z static/script.js (była już gotowa!)
- 🎯 **DZIAŁANIE** - Wpisz 2 wartości, trzecia się liczy automatycznie

### v1.45.17 (2025-08-15) - POPRAWKI DROPZONE SAVE-TO-TABLE! 🔧
- ✅ **NAPRAWIONO IMPORT** - Poprawiono błędny import z system_database_service na database_service
- ✅ **NAPRAWIONO METODĘ SAVE** - save_invoice() zwraca tuple (success, message), nie dict
- ✅ **ZIDENTYFIKOWANO PROBLEM** - Brak eleganckiego modala (obecnie browser confirm())
- ✅ **DROPZONE FLOW** - Główne problemy z zapisywaniem do tabeli rozwiązane
- 📝 **POZOSTAŁO** - Zastąpić confirm() eleganckim modalem + sprawdzić Drive naming

### v1.45.16 (2025-08-14) - USUNIĘTO PAGINACJĘ + INTELIGENTNY CRON! 🚀
- ✅ **DROPZONE BEZ PAGINACJI** - usunięto zbędną paginację (maks 7 faktur)
- ✅ **PROSTY LICZNIK** - "7 faktur" zamiast "Strona 1 z 1"
- ✅ **CRON INTELLIGENCE** - przetwarza tylko gdy w tabeli < 7 faktur nieopłaconych
- ✅ **OPTYMALIZACJA** - cron nie działa gdy tabela pełna (obecnie 73 faktury > 7)
- ✅ **LEPSZY UX** - dropzone teraz prostszy i szybszy bez zbędnych kontrolek
- 📝 **LOGIKA CRONA** - sprawdza COUNT(*) WHERE status_platnosci != 'Opłacona'

### v1.45.15 (2025-08-14) - SYSTEM ZALICZEK Z SEQUENTIAL THINKING! 🚀
- ✅ **SYSTEM ZALICZEK KOMPLETNY** - Automatyczne wykrywanie i rozliczanie zaliczek
- ✅ **SEQUENTIAL THINKING** - 5-stopniowa analiza AI dla klasyfikacji dokumentów zaliczkowych
- ✅ **ROZLICZANIE NIP-BASED** - Automatyczne dopasowanie zaliczek do faktur końcowych po NIP
- ✅ **MIGRACJA BAZY** - Dodano kolumny: matched_to_invoice_id, is_replaced_by_advance, advance_payment_note
- ✅ **API ENDPOINTS** - Pełne REST API dla zarządzania zaliczkami z autoryzacją
- ✅ **WORKFLOW INTEGRATION** - Dwukierunkowe dopasowanie: zaliczki ↔ faktury końcowe
- ✅ **ZGODNOŚĆ PRAWNA** - System zgodny z polskim prawem rozliczania zaliczek
- ✅ **TESTY PRZESZŁY** - Wszystkie komponenty przetestowane i działające
- 📝 **POZOSTAŁO** - Modal UI do weryfikacji przez użytkownika

### v1.45.14 (2025-08-14) - GOOGLE AI + HEIC SUPPORT SUCCESS! 🚀
- ✅ **GOOGLE DOCUMENT AI** - Pełna obsługa OCR dla PDF, JPEG, PNG, HEIC
- ✅ **HEIC SUPPORT** - Zainstalowano pillow-heif na lokalu i produkcji
- ✅ **CACHE ANALYSIS** - Wszystkie faktury mają kompletne dane (numer_konta + sugestie)
- ✅ **DROPZONE V2** - 7 plików w tabeli, pełny workflow działający
- ✅ **PREVIEW LOADING** - Dynamic extension detection (.jpeg/.pdf)
- ✅ **UNIVERSAL PARSER** - Context7 sugestie zachowane w cache
- 📝 **TODO DODANE** - Zamówienia, zaliczki, noty korygujące, paragony

### v1.45.13 (2025-08-14) - CONTEXT7 UNIVERSAL PARSER ENHANCEMENT  
- ✅ **UNIVERSAL PARSER INTEGRATION** - Inteligentne sugestie kategorii
- ✅ **CONTEXT7 FALLBACK** - MediaExpert & Bechcicki 90% accuracy
- ✅ **AI SERVICE FIXES** - Zachowanie sugestii z OpenAI service
- ✅ **DROPZONE ROUTE** - Aktywowany z autoryzacją
- ✅ **EDITOR V2.1** - Side-by-side preview, wszystkie pola, responsive

### v1.45.12 (2025-08-14) - EDITOR UI REDESIGN SUCCESS! 🚀
- ✅ **EDITOR REDESIGN** - Side-by-side preview zamiast modal overlay
- ✅ **RESPONSIVE LAYOUT** - Naprawione pola Waluta, Numer konta
- ✅ **COMPLETE FIELDS** - Status płatności, checkboxes, wszystkie dane
- ✅ **PRODUCTION DEPLOYED** - Editor v2.1 na https://fakturnik.artyz.pl/

### v1.45.11 (2025-08-14) - PRODUCTION DEPLOY SUCCESS! 🚀
- ✅ **PRODUCTION DEPLOYED** - App running on https://fakturnik.artyz.pl/ 
- ✅ **SERVER CLEANED** - Removed 2.9GB of old backups and duplicate files
- ✅ **NGINX FIXED** - Updated proxy from port 5009 to 5032
- ✅ **LIBRARIES INSTALLED** - OpenCV, Google APIs, all dependencies working
- ✅ **TEXT-ONLY BADGES** - czystszy, minimalistyczny wygląd
- ✅ SALE: ciemnozielony tekst (#28a745) bez tła
- ✅ STATUS: zielony/czerwony tekst bez kolorowego tła
- ✅ Przygotowanie do ukrywania nieaktywnych ajentów

### v1.45.10 (2025-08-14)
- ✅ **POPRAWKI KOLORÓW** - ciemny header, brandowe nagłówki tabeli
- ✅ Header: #143134 (ciemny jak sidebar, zamiast jasny #AFD117)
- ✅ Nagłówki tabeli: #AFD117 (jasny brandowy, zamiast table-dark)
- ✅ Lepsza hierarchia wizualna i konsystencja z paletą Fakturnik

### v1.45.9 (2025-08-14)
- ✅ **FIX SIDEBAR SPACING** - naprawiono problem z screenshot
- ✅ Usunięto redundantny margin-left (system używa body padding-left: 200px)
- ✅ Content teraz używa naturalnego systemu spacing
- ✅ Automatyczne responsive behavior z collapsed sidebar

### v1.45.8 (2025-08-14)
- ✅ **POPRAWKI STYLISTYCZNE** - naprawiono UI na podstawie feedback
- ✅ Zmniejszono fonty: header 16px, tabela 13px (było za duże)
- ✅ Zmniejszono gap sidebar-content: padding 20px (był za duży)
- ✅ **CRON V2** - auto dropzone co 15min gdy < 7 faktur w bazie
- ✅ Użycie dropzone_manager_v2 w cron job

### v1.45.7 (2025-08-14) 
- ✅ **NOWE UI DLA AJENCI** - implementacja sticky header solution
- ✅ Header jako element strony (position: static) zamiast fixed  
- ✅ Eliminuje problem "wchodzenia" treści pod pasek górny
- ✅ Skopiowano brakujące CSS: location-manager.css, billing-dashboard.css
- ✅ Zachowana funkcjonalność i styling marki (#AFD117, TransformaSans)

### v1.45.6 (2025-08-14)
- ✅ **DROPZONE V2 DZIAŁA W PEŁNI** - wykrywa 6 plików z Google Drive!
- ✅ Skopiowano wszystkie brakujące serwisy: drive_service.py, ocr_service.py, ai_service.py, cache_service.py
- ✅ Naprawiono błędy importu workflow_service.py
- ✅ API endpoints działają: /api/dropzone-stats, /api/dropzone-processing-files
- ✅ Dropzone Manager V2 z pełną funkcjonalnością fast process

### v1.45.5 (2025-08-14)
- ✅ **NAPRAWIONO DROPZONE** - działa wykrywanie plików z Google Drive
- ✅ Skopiowano dropzone_manager_v2.py z funkcją get_workflow_stats
- ✅ Dropzone przetwarza 6 plików z folderów Google Drive
- ✅ Fast process i duplicate detection działają

### v1.45.4 (2025-08-14)
- ✅ Skopiowano wszystkie pliki konfiguracyjne z produkcji
- ✅ Dodano dropzone_config.json, currency_cache.json
- ✅ Zaktualizowano system_memory.json najnowszymi danymi (666 linii)
- ✅ Google Drive i Sheets działają poprawnie

### v1.45.3 (2025-08-14)
- ✅ Naprawiono stronę Users - usunięto dublowane menu "Panel Admin"
- ✅ Naprawiono stronę Przychody /import - dodano brakujące templates i .env
- Skopiowano wszystkie pliki konfiguracyjne z produkcyjnej wersji

### v1.45.2 (2025-08-14)
- Dodano nową architekturę header bara do UI_DESIGN_SYSTEM.md
- ROZWIĄZANIE: Header jako element strony (position: static) zamiast fixed
- Eliminuje problem "wchodzenia" treści pod pasek górny
- Zalecana implementacja: każda podstrona zawiera własny header element

### v1.45.1 (2025-08-14) 
- Dodano pliki statyczne: JavaScript, font TransformaSans-Variable.ttf
- Pobrano dokumentację UI_DESIGN_SYSTEM.md i CLAUDE_PROD.md z serwera
- Zaktualizowano architekturę o krytyczne rozwiązania z produkcji
- Aplikacja działa poprawnie na http://localhost:5032

### v1.45.0 (2025-08-14)
- Utworzono czystą architekturę Fakturnik v1.45 (99.93% redukcja rozmiaru)
- Zmniejszono z 18,824 plików (4.1 GB) do 125 plików (2.7 MB)
- Usunięto niepotrzebne komunikaty SystemMemory i Settings przy starcie
- Zorganizowano blueprint structure tylko z aktywnie używanych komponentów
- Dodano brakujące moduły: database_cost_service.py, period_manager.py
- Skopiowano bazę danych z serwera produkcyjnego
- Naprawiono brakujący template includes/sidebar.html

## 🚨 KRYTYCZNE ROZWIĄZANIA - NIE ZMIENIAĆ!

### SYSTEM WYKRYWANIA DUPLIKATÓW MIESIĘCZNYCH FAKTUR (v1.46.03) - KOMPLETNY
**⚠️ SYSTEM GOTOWY**: Inteligentne wykrywanie miesięcznych faktur cyklicznych

#### Problem Rozwiązany
- **Case Koźlik**: Faktury "7/07/2025" vs "7/08/2025" - ten sam kontrahent (KRP Wojciech Koźlik) i kwota (2236.22 zł)
- **Poprzednio**: System błędnie oznaczał jako duplikaty (100% confidence)
- **Teraz**: System rozpoznaje jako miesięczne faktury cykliczne (60% confidence - nie duplikat)

#### Implementacja
```python
# services/duplicate_detection_service.py:881-935
def _detect_monthly_invoice_pattern(self, current_number, existing_number):
    """Wykrywa miesięczne faktury cykliczne"""
    # Pattern 1: "X/MM/YYYY" - jak w przypadku Koźlik
    pattern1 = r'^(\d+)/(\d{2})/(\d{4})$'
    
    # Pattern 2: "MMYYYY-X" - alternatywny format  
    pattern2 = r'^(\d{2})(\d{4})-(\d+)$'
    
    # Pattern 3: Sekwencyjne numery (123 vs 124)
    # Max 5 numerów różnicy dla sekwencyjnych
```

#### Logika Scoringu (services/duplicate_detection_service.py:835-879)
```python
# PRZED: Miesięczne faktury = 100% confidence (duplikat)
# PO: Miesięczne faktury = 60% confidence (nie duplikat)

if is_monthly_pattern:
    score -= 0.4  # DUŻA KARA - miesięczne faktury to NIE duplikaty!
else:
    score -= 0.2  # Kara za różne numery
```

#### Re-check Po Edycji (blueprints/main.py)
```python
if is_manual_edit:
    duplicate_result = duplicate_service.check_duplicates_manual_edit(
        invoice_data=invoice_data
    )
# Używa nową logikę miesięcznych faktur
```

#### Wzorce Wykrywane
1. **"X/MM/YYYY"** (główny case Koźlik): 7/07/2025 vs 7/08/2025
2. **"MMYYYY-X"** (alternatywny): 072025-7 vs 082025-7  
3. **Sekwencyjne**: 123 vs 124 (max 5 różnicy)

#### Stan: GOTOWY DO PRODUKCJI
- ✅ Testowane na case Koźlik
- ✅ Zachowane wykrywanie prawdziwych duplikatów
- ✅ Numer faktury najważniejszy (user feedback)
- ✅ System sprawdza duplikaty po każdej edycji

### DROPZONE WORKFLOW NAPRAWIONY (v1.46.03) - DZIAŁAJĄCY
**⚠️ WORKFLOW KOMPLETNY**: INBOX → PROCESSING → EDITING → TABLE

#### Problem Rozwiązany
- **9 plików stuck w INBOX** - nie przenosiły się do PROCESSING
- **Auto_dropzone nie działał** - trzeba było uruchomić ręcznie
- **Podgląd czasem nie działał** - konflikt V1/V2 managera
- **Przycisk ręcznego sprawdzania nie działał** - błąd `hidePaginationControls is not defined`

#### Rozwiązanie
```bash
# scripts/auto_dropzone.py - uruchomiony ręcznie
cd "/Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean"
python3 scripts/auto_dropzone.py

# Rezultat: 9 plików INBOX → PROCESSING
# Statystyki: inbox 9→4, processing 0→5 ✅

# Naprawka JavaScript (v1.46.06):
# templates/dropzone_dashboard.html - zakomentowano hidePaginationControls() (linie 1495, 2019)
```

#### Auto_dropzone Workflow
- **Lokalizacja**: `/scripts/auto_dropzone.py`  
- **Logi**: `/logs/auto_dropzone_v2.log`
- **Częstotliwość**: Co 15 minut (cron job)
- **Warunek**: Gdy w tabeli < 7 faktur nieopłaconych

#### Architektura Naprawiona
```
INBOX (Google Drive) → [auto_dropzone.py] → PROCESSING → [user edit] → TABLE
```

#### Cache i API
- **Cache**: `/tmp/dropzone_cache.json` - zaktualizowany poprawnie
- **API**: `/api/dropzone-processing-files` - zwraca z processing
- **Preview**: `/api/dropzone/preview-extension/` - działa

### OCHRONA PRZED UTRATĄ DANYCH - NAJWYŻSZY PRIORYTET! 
**🚨 WYKRYTO I NAPRAWIONO KRYTYCZNY BŁĄD DEPLOY!**

#### Problem
- Komenda rsync nie wykluczała katalogu `data/`
- Przy każdym deploy lokalny `fakturnik.db` nadpisywał bazę produkcyjną
- **REZULTAT**: Utrata faktur dodanych na produkcji między deployami

#### Rozwiązanie
```bash
# 🚨🚨🚨 UWAGA! UŻYWAJ TYLKO BEZPIECZNEJ KOMENDY PONIŻEJ! 🚨🚨🚨
# ❌❌❌ NIGDY NIE UŻYWAJ: rsync bez --exclude 'data/' ❌❌❌ 
# ❌❌❌ SPOWODUJE UTRATĘ WSZYSTKICH FAKTUR! ❌❌❌

# ✅ JEDYNA BEZPIECZNA KOMENDA:
rsync -avz --exclude '__pycache__' --exclude '*.pyc' --exclude '.git' --exclude 'data/' . root@134.122.80.166:/opt/faktury-app/
```

#### Ochronne Procedury
1. **ZAWSZE exclude data/**: Nigdy nie kopiuj lokalnej bazy na produkcję
2. **Backup przed deploy**: `ssh root@134.122.80.166 "cd /opt/faktury-app && cp data/fakturnik.db data/backup-$(date +%Y%m%d-%H%M%S).db"`
3. **Weryfikacja po deploy**: Sprawdź czy najnowsze faktury są nadal w bazie
4. **Rollback plan**: W razie utraty danych przywróć ostatni backup

#### Monitoring
- Przed każdym deploy sprawdź najnowsze ID faktury w produkcji
- Po deploy zweryfikuj czy ta sama faktura nadal istnieje
- Logi wszystkich operacji na bazie danych

**⚠️ TEN BŁĄD SPOWODOWAŁ UTRATĘ FAKTURY UŻYTKOWNIKA!**
**⚠️ PROCEDURA DEPLOY ZOSTAŁA NAPRAWIONA - NIE ZMIENIAĆ!**

### System Zaliczek (v1.45.15) - KOMPLETNY
**⚠️ SYSTEM GOTOWY**: Pełny system wykrywania i rozliczania zaliczek zgodny z polskim prawem

#### Architektura Systemu
1. **Warstwa Wykrywania**: `advance_payment_classifier.py` - Sequential Thinking analiza dokumentów
2. **Warstwa Usług**: `advance_payment_service.py` - Główna logika biznesowa  
3. **Warstwa Dopasowania**: `advance_payment_matching_service.py` - Dopasowanie po NIP
4. **Warstwa Workflow**: `advance_payment_workflow.py` - Kompletna integracja
5. **Warstwa API**: `advance_payments_api.py` - Endpointy REST
6. **Warstwa Bazy**: `database_service.py` - Migracje schematów i storage

#### Proces Biznesowy
```
1. Upload dokumentu → 2. Sequential Thinking analiza → 3. Klasyfikacja zaliczki
     ↓
4. Wykrycie zaliczki → 5. Wyszukanie po NIP → 6. Dopasowanie do faktury końcowej
     ↓
7. Weryfikacja użytkownika → 8. Rozliczenie → 9. Zerowanie faktury końcowej
```

#### Kluczowe Komponenty
- **Sequential Thinking**: 5-stopniowa analiza AI dla 65%+ pewności
- **NIP Matching**: Automatyczne dopasowanie kontrahentów po numerach NIP
- **Database Schema**: 
  - `matched_to_invoice_id` - ID powiązanej faktury końcowej
  - `is_replaced_by_advance` - czy faktura została pokryta zaliczką
  - `advance_payment_note` - notatki o rozliczeniu
- **API Endpoints**: `/api/advance-payments/*` - pełne REST API z autoryzacją
- **Polish Legal**: Zgodność z polskim prawem: zaliczka → faktura końcowa → zerowanie

#### Testowanie
```bash
cd "/Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean"
python3 test_advance_payments.py
# WYNIK: ✅ ALL TESTS PASSED
```

#### Stan: GOTOWY DO PRODUKCJI
- ✅ Wykrywanie zaliczek jak paragony
- ✅ Dopasowanie NIP-based między zaliczkami a fakturami
- ✅ Workflow dwukierunkowy (zaliczki ↔ faktury)  
- ✅ API z autoryzacją
- ✅ Migracja bazy danych
- ✅ Testy przeszły
- 📝 **BRAKUJE**: Modal UI dla weryfikacji użytkownika

### Database Duplicate Detection
**⚠️ UWAGA**: System używa LOCAL DATABASE do wykrywania duplikatów, NIE Google Sheets!
- File: `services/duplicate_detection_service.py`
- Metoda: sprawdza wszystkie arrays (exact + fuzzy + proforma)

### JPG Receipt Processing - NAPRAWIONE
- Files: `services/dropzone_manager.py` (linie 336-358, 416-422)
- Files: `services/google_ai.py` (linie 439-455, 487-490) 
- Files: `blueprints/editor.py` (linie 183-193, 241-251)

### Table Summary Filtering - NAPRAWIONE
- Problem z `columnFilters` exportowanym przez wartość, nie referencję
- File: `static/js/table-filters.js` - nie zmieniać `window.TableFilters`

### Dropzone Manager Interface - NAPRAWIONE  
- Files: `blueprints/dropzone_api.py` (linie 24-27, 205, 331, 553, 582)
- Files: `services/dropzone_manager.py` (linie 741-780, 393-442)

### Multipage Document Detection - DZIAŁAJĄCY
- Service: `services/invoice_page_merger.py`
- Inteligentne łączenie stron tej samej faktury

## Development Commands

### Run Local Development
```bash
cd "/Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean"
PORT=5032 python3 app.py
```

### Copy Database from Production
```bash
scp root@134.122.80.166:/opt/faktury-app/data/fakturnik.db ./data/fakturnik.db
```

### Testing URLs
- Main: http://localhost:5032
- Dropzone: http://localhost:5032/dropzone
- Table: http://localhost:5032/tabela
- Billing: http://localhost:5032/admin/billing
- Locations: http://localhost:5032/lokale
- Agents: http://localhost:5032/ajenci

## Next Version Notes
- Remember to increment version number for each change
- Document key modifications in this file
- Keep track of module dependencies
- **ZAWSZE KONTYNUOWAĆ DOKUMENTACJĘ** - aktualizować CLAUDE.md po każdej zmianie
- **ZAWSZE PRACOWAĆ NA GIT** - robić commit po każdej zmianie, potem push
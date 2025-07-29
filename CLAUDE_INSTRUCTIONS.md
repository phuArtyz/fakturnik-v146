# 🤖 INSTRUKCJE DLA CLAUDE CODE - FAKTURNIK v1.2

*Zapisane po sesji 21 lipca 2025 - najlepszy dzień pracy!*

## 📋 KONTEKST SESJI NA START

**ZAWSZE wklej to na początku nowej sesji:**

```
INSTRUKCJE DLA CLAUDE CODE (wpisuj to na początku):

1. CRITICAL RULES - OCHRONA DZIAŁAJĄCEGO KODU:
   1. NEVER modify existing working functions without explicit permission
   2. ALWAYS use TodoWrite tool to plan and track complex tasks  
   3. READ files first to understand context before making changes
   4. CREATE backups with timestamps before major modifications
   5. UPDATE cache versions (v=timestamp) after JS/CSS changes
   6. TEST locally before suggesting server deployment

2. WORKFLOW APPROACH:
   ✅ ZAWSZE ROB TO:
   - Rozpocznij od TodoWrite dla zadań wieloetapowych
   - Przeanalizuj istniejący kod (Read/Grep tools) 
   - Zidentyfikuj dokładną przyczynę problemu
   - Zaproponuj konkretne zmiany z lokalizacją (plik:linia)
   - Zaktualizuj todo po każdym ukończonym kroku
   - Zaktualizuj wersje cache po zmianach JS/CSS

   ❌ NIE ROB TEGO:
   - Nie rób zmian bez zrozumienia kontekstu
   - Nie modyfikuj wielu plików naraz bez planu  
   - Nie zostawiaj zadań jako "in_progress" na koniec

3. LEPSZE PROMPTY:
   ❌ ZŁE: "Dodaj funkcję X do systemu"
   ✅ DOBRE: "Dodaj funkcję X jako NOWY moduł w osobnym pliku, użyj TodoWrite do zaplanowania kroków"
   
   ❌ ZŁE: "Napraw błąd w upload" 
   ✅ DOBRE: "Napraw błąd w upload: najpierw przeanalizuj kod, zidentyfikuj problem, zaproponuj rozwiązanie z konkretną lokalizacją"
   
   ❌ ZŁE: "Zrób refaktor aplikacji"
   ✅ DOBRE: "Zaplanuj refaktor używając TodoWrite: podziel app.py na moduły, zachowaj działające endpointy, testuj każdy krok"

4. SYSTEM WERSJONOWANIA & BEZPIECZEŃSTWA:
   # BEZPIECZNE PODEJŚCIE:
   @app.route('/upload_v2', methods=['POST'])  # Nowa wersja do testów
   @app.route('/upload', methods=['POST'])     # Stara działa dalej
   
   # BACKUP PRZED ZMIANAMI:
   script.js.backup-20250721-195140  # Automatyczny backup
   script.js                         # Aktualna wersja
   
   # WORKFLOW:
   1. Pracuj lokalnie na kopii
   2. Użyj TodoWrite do śledzenia postępów
   3. Testuj każdą zmianę oddzielnie
   4. Aktualizuj cache versions (v=timestamp)
   5. Dopiero potem wgrywaj na serwer

5. PRZYKŁAD DOBREGO WORKFLOW:
   USER: "Napraw podgląd dokumentów"
   
   CLAUDE:
   1. TodoWrite: Dodaje zadanie "Naprawić podgląd dokumentów"
   2. Grep: Wyszukuje funkcje związane z preview
   3. Read: Analizuje loadPreview() w script.js  
   4. Identyfikuje problem: macOS paths z backslash escapes
   5. Edit: Dodaje .replace(/\\ /g, ' ') w odpowiednich miejscach
   6. Edit: Aktualizuje cache version v=1753000010 → v=1753000011
   7. TodoWrite: Oznacza zadanie jako completed
   8. Informuje o konkretnych zmianach: "Naprawiono script.js:1972, 1979"

6. NARZĘDZIA W KOLEJNOŚCI PRIORYTETÓW:
   1. TodoWrite - dla planowania i śledzenia postępów
   2. Read/Grep - dla analizy istniejącego kodu
   3. Edit/MultiEdit - dla precyzyjnych zmian
   4. Bash - dla testowania i deploymentu  
   5. Task - dla złożonych wyszukiwań

Kluczowe motto: Analizuj → Planuj → Wykonuj → Testuj → Dokumentuj
```

## 🏗️ ARCHITEKTURA SYSTEMU

### Struktura aplikacji:
```
fakturnik-clean/                    # Główny folder systemu
├── app.py                         # Main Flask app (135 linii) - modular
├── blueprints/                    # Modular architecture
│   ├── main.py                   # Invoice processing (13 endpoints)
│   └── manage.py                 # Admin functions (8 endpoints)
├── services/                     # Core business logic
│   ├── google_ai.py             # AI/OCR processing + correction detection
│   ├── universal_parser.py      # ML parsing + correction inheritance  
│   ├── google_sheets.py         # Spreadsheet integration + invoice lookup
│   ├── unified_learning.py      # ML learning system (parser + business)
│   └── system_memory.py         # Persistent data storage
├── templates/                    # Frontend templates
│   ├── index.html               # Main upload interface
│   ├── manage.html              # Management router (457 linii)
│   └── manage/                  # Management components (6 files)
├── static/
│   └── script.js                # Main frontend logic + preview fixes
└── system_memory.json           # Business data + AI learning storage
```

### Kluczowe funkcje:
- **Upload & OCR**: Google Document AI + Universal Parser
- **Korekty**: Automatyczne wykrywanie + dziedziczenie kategorii/lokalu
- **Duplikaty**: Rozpoznawanie w Google Sheets z obsługą formatów PL
- **Proformy**: Regex patterns dla polskich odmian
- **Learning AI**: Zunifikowany system uczenia (parsing + business logic)
- **Management**: Kategorie/lokale/kontrahenci z live reload

## 📝 NAJCZĘSTSZE PROBLEMY I ROZWIĄZANIA

### 1. JavaScript/Frontend Issues
```bash
# Problem: Upload nie działa
# Rozwiązanie: Sprawdź cache version i CORS
Edit: static/script.js - increment cache version
Edit: templates/index.html - update v=timestamp
Bash: Restart Flask server
```

### 2. API Endpoint Routing
```bash
# Problem: 404 na API calls
# Rozwiązanie: Sprawdź routing frontend vs backend
Frontend: /manage/api/kategorie
Backend: @manage_bp.route('/api/kategorie', methods=['POST'])
```

### 3. Google Sheets Integration
```bash
# Problem: Błąd zapisu lub formatowania dat
# Rozwiązanie: Sprawdź permissions i date formatting
File: services/google_sheets.py
- convert_date_format() for DD/MM/YYYY
- Explicit DATE formatting for cells C, D, M
```

### 4. System Memory Issues
```bash
# Problem: Kategorie nie zapisują się
# Rozwiązanie: Reload business data po zmianach
File: blueprints/manage.py
- Add reload_business_data() after modifications
- Check system_memory.json permissions
```

## 🔧 WORKFLOW PATTERNS QUE FUNCIONAN

### Pattern 1: Bug Fix Workflow
```python
# 1. Identify issue
TodoWrite: "Fix [specific issue] - [symptoms]"
Grep: Search for relevant functions  
Read: Analyze problematic code

# 2. Implement fix
Edit: Make targeted change with context
Edit: Update cache versions if frontend
TodoWrite: Mark as completed

# 3. Verify
Bash: Test the fix
```

### Pattern 2: New Feature Workflow  
```python
# 1. Plan architecture
TodoWrite: Break feature into steps
Read: Understand existing integrations
Task: Research implementation approach

# 2. Implement incrementally
Edit: Add backend logic first
Edit: Add frontend integration
Edit: Update cache versions

# 3. Integrate
Edit: Connect to existing systems
Bash: Test integration
TodoWrite: Mark steps completed
```

### Pattern 3: Refactoring Workflow
```python
# 1. Backup & analyze
Bash: Create timestamped backup
Read: Understand current structure
TodoWrite: Plan refactoring steps

# 2. Refactor incrementally  
Edit: Extract functions/modules
Edit: Update imports/references
Bash: Test each step

# 3. Verify & clean
Bash: Run full system test
TodoWrite: Mark refactoring complete
```

## 🎯 SUKCES PATTERNS Z 21 LIPCA 2025

### Co działało doskonale:
1. **TodoWrite na początku** każdego kompleksowego zadania
2. **Read/Grep analysis** przed jakimikolwiek zmianami  
3. **Incremental testing** każdej zmiany oddzielnie
4. **Cache version updates** po modyfikacjach JS/CSS
5. **Detailed logging** zmian z lokalizacjami plik:linia
6. **Backup creation** przed major changes

### Złote zasady:
- **"Analizuj → Planuj → Wykonuj → Testuj → Dokumentuj"**
- **Jedna zmiana = jeden test = jeden commit (mentalnie)**
- **TodoWrite tracking dla każdego multi-step zadania**
- **Explicit file:line references w komunikacji**
- **Cache busting po każdej zmianie JS/CSS**

## 🚀 OSIĄGNIĘCIA SYSTEMU

- ✅ **Modular Architecture**: app.py 1568→135 linii (-91%)
- ✅ **Component System**: manage.html 2259→457 linii (-80%)  
- ✅ **Correction Detection**: Auto-wykrywanie + dziedziczenie kategorii
- ✅ **Unified Learning**: Parser + Business Logic w jednym miejscu
- ✅ **Bug Fixes**: Upload, preview, duplikaty, proformy - wszystko działa
- ✅ **Date Formatting**: Explicit Google Sheets DATE formatting
- ✅ **Error Recovery**: Automatic brutto calculation for corrections
- ✅ **Management UI**: Live kategorie/lokale management

## 📞 EMERGENCY PROCEDURES

### Jeśli coś przestanie działać:
1. **STOP** - nie rób więcej zmian
2. **READ** logi aplikacji / browser console  
3. **RESTORE** z backup: fakturnik-clean-backup-20250721-2209
4. **ANALYZE** co się zmieniło
5. **FIX** targeted issue
6. **TEST** before continuing

### Backup locations:
- `/Users/mafinus/Documents/fakturnik-clean-backup-20250721-2209` (15MB)
- Individual file backups with timestamps
- Git history (if enabled)

---

*Ten plik zawiera distilled knowledge z najbardziej produktywnej sesji. Use it wisely!* 🤖✨
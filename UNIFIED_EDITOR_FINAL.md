# 🎯 UNIFIED EDITOR - Dokumentacja finalna

## Architektura rozwiązana

### Problem przed refactorem:
- Upload i edytor były w jednym pliku (upload.html)
- Nie było możliwości edycji plików przetworzonych automatycznie (dropzone)
- Ciągłe konflikty przy próbach dodania folder watchera

### Rozwiązanie - separacja concerns:
```
OLD: upload.html (upload + edit w jednym)
NEW: upload_simple.html (tylko upload) + editor.html (tylko edit)
```

## Implementacja

### 1. Pliki systemu:

#### templates/upload_simple.html
- **Cel**: Tylko upload area i przetwarzanie plików
- **Po przetworzeniu**: Redirect do `/editor?source=upload&id={session_id}`
- **Status**: ✅ Gotowy

#### templates/editor.html  
- **Cel**: Uniwersalny edytor obsługujący wszystkie źródła danych
- **Źródła**: `upload`, `dropzone`, `edit` (existing)
- **Funkcje**: Formularz + podgląd + zapis
- **Status**: ✅ Gotowy z podglądem

#### blueprints/editor.py
- **Route**: `/editor` - uniwersalny edytor
- **API**: `/api/editor-data` - ładowanie danych z różnych źródeł
- **API**: `/api/editor-save` - zapis niezależnie od źródła
- **Status**: ✅ Gotowy

### 2. Universal Data API
```python
# Jeden endpoint obsługuje wszystkie źródła:
/api/editor-data?source=upload&id=xyz     # Po upload
/api/editor-data?source=dropzone&id=abc   # Z folder watcher
/api/editor-data?source=edit&id=123       # Edycja istniejącej
```

### 3. Session storage pattern:
```python
# Upload data
session[f'upload_data_{session_id}'] = {...}

# Dropzone data  
session[f'dropzone_data_{session_id}'] = {...}

# Edit data (TODO: z bazy danych)
```

## Status implementacji ✅

### Gotowe komponenty:
1. **Upload separation** - `upload_simple.html` tylko upload
2. **Universal editor** - `editor.html` obsługuje wszystkie źródła
3. **Data API** - zunifikowane ładowanie danych
4. **Preview system** - iframe + toggle button w edytorze
5. **Session handling** - dane przekazywane przez session storage
6. **Dropzone integration** - pełna integracja z folder watcher

### Rozwiązane problemy:
1. **Modal vs inline** - zastąpiony inline email field
2. **Preview errors** - naprawiony auth + ścieżki JavaScript
3. **JavaScript syntax** - naprawione missing braces
4. **Missing preview** - dodany iframe i przycisk toggle

## Workflow użytkownika

### Scenariusz A: Manual Upload
1. User → `/upload_simple.html` 
2. Wybiera pliki → przetwarza → redirect `/editor?source=upload&id=xyz`
3. Editor → ładuje dane z session → wyświetla formularz + podgląd
4. User → edytuje i zapisuje

### Scenariusz B: Dropzone (automatyczny)
1. System → skanuje Google Drive inbox
2. Nowy plik → download → OCR → AI → zapisz w session
3. Notification/alert → `/editor?source=dropzone&id=abc`
4. User → weryfikuje dane i zapisuje

### Scenariusz C: Edit existing
1. User → kliknie "Edytuj" przy istniejącej fakturze
2. Redirect → `/editor?source=edit&id=123`
3. Editor → ładuje z bazy danych
4. User → edytuje i zapisuje

## Następne kroki

### 1. Integracja z bazą danych
- `get_existing_data()` - ładowanie istniejących faktur
- Pełny CRUD dla edycji

### 2. Automatyczne polling (opcjonalne)
```python
# Scheduled task co 10 minut
check_and_process_new_files()
```

### 3. Notyfikacje dla użytkowników
- Email alerts o nowych plikach do weryfikacji
- Dashboard z pending items

## Struktura kodu

### Zasada Single Responsibility:
- `upload_simple.html` = tylko upload
- `editor.html` = tylko edycja  
- `dropzone_manager.py` = tylko Google Drive workflow
- `editor.py` = tylko universal data handling

### Korzyści architektury:
1. **Możliwość dropzone** - editor niezależny od upload
2. **Łatwość testowania** - każdy komponent osobno
3. **Przyszłe rozszerzenia** - łatwe dodanie nowych źródeł danych
4. **Maintenance** - zmiany w jednym nie wpływają na pozostałe

---
*Zapisano: 2025-08-03 - Unified Editor gotowy do produkcji*
# 🔄 DROPZONE WORKFLOW - Kompletna konfiguracja

## Architektura systemu

### 1. Google Drive Folder IDs
```python
# config/settings.py
WORKFLOW_INBOX_FOLDER_ID = '1sO2LeAZfZUUSvXH18JXk_0tbZBXc1_xx'
WORKFLOW_PROCESSING_FOLDER_ID = '15Bptbmk-5-oqbdcKonM944pCu4teGiP0'
WORKFLOW_PROCESSED_FOLDER_ID = '1gfY8K_t7ZSgmIJWahhXa5j2hTty3-HQD'
WORKFLOW_ERRORS_FOLDER_ID = '1pdmC14SffHzC6lSS8-WYVRa_FeA4YPX7'
```

### 2. Workflow schematic
```
User → inbox → processing → processed
                      ↓
                   errors (jeśli błąd)
```

## Implementacja

### services/dropzone_manager.py
- **Klasa**: `DropzoneManager`
- **Główne funkcje**:
  - `check_inbox_for_new_files()` - skanuje inbox za nowymi plikami
  - `process_dropzone_file()` - pełny workflow: download → OCR → AI → move
  - `move_file_to_folder()` - przenoszenie z fallbackiem (copy+delete)

### blueprints/editor.py
- **Endpoint**: `/api/check-dropzone` - manual trigger
- **Endpoint**: `/api/check-dropzone-simple` - test bez przenoszenia plików
- **Integration**: Unified Editor z `source=dropzone`

## Status implementacji ✅

### Gotowe funkcje:
1. **Google Drive API** - autoryzacja service account
2. **File scanning** - automatyczne wykrywanie nowych PDF w inbox
3. **OCR processing** - Google Document AI z obsługą tuple returns
4. **AI analysis** - OpenAI GPT-4o-mini z fallbackiem
5. **File movement** - z automatycznym fallbackiem przy problemach uprawnień
6. **Unified Editor** - sesyjne dane dla edycji po przetworzeniu
7. **Error handling** - przenoszenie do errors folder przy błędach

### Uprawnienia Google Drive:
- **Service Account**: Ma uprawnienia Content Manager
- **Shared Drive**: Wszystkie foldery workflow
- **Status**: ✅ Rozwiązane (poprzednio były problemy z move operations)

### Testowanie:
- **Endpoint**: `/api/check-dropzone-simple` (nie przenosi plików)
- **Endpoint**: `/api/test-drive-permissions` (diagnostyka uprawnień)
- **Status**: Gotowe do testów produkcyjnych

## Następne kroki

### 1. Test pełnego workflow
```bash
POST /api/check-dropzone-simple
# Sprawdzi pliki w inbox, przetworzy je, zostawi w inbox
```

### 2. Test z przenoszeniem
```bash
POST /api/check-dropzone
# Pełny workflow z przenoszeniem mellem folderami
```

### 3. Automatyczne polling (przyszłość)
```python
# Cron job lub scheduled task co 10 minut
check_and_process_new_files()
```

## Integracja z Unified Editor

### Przepływ danych:
1. **Dropzone** → przetworzy plik → zapisze w session jako `dropzone_data_{session_id}`
2. **Redirect** → `/editor?source=dropzone&id={session_id}`
3. **Editor** → załaduje dane z session → wyświetli formularz z podglądem
4. **Save** → standardowy workflow zapisu faktury

### Session format:
```python
session[f'dropzone_data_{session_id}'] = {
    'invoice_data': {...},           # Sparsowane dane faktury
    'preview_file': 'dropzone_xxx.pdf',
    'original_filename': 'faktura.pdf',
    'processed_at': timestamp,
    'file_id': 'google_drive_file_id'
}
```

---
*Zapisano: 2025-08-03 - Dropzone workflow gotowy do testów*
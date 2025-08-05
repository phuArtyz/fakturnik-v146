# 🎯 UNIFIED EDITOR - Plan Refactoru

## 📋 PROBLEM DO ROZWIĄZANIA

### Obecny stan:
- **Upload + Editor w jednej stronie** (działający, ale nieczytelny)
- **Nieudana próba rozdzielenia** (editor.html + session storage)
- **Folder wrzutowy nie działa** - brak sposobu na automatyczne otwarcie edytora

### Co potrzebujemy:
- **Jeden edytor** działający dla wszystkich źródeł
- **Folder wrzutowy** → auto-processing → edytor
- **Manual upload** → edytor  
- **Identyczny wygląd i UX** jak obecnie

## 🏗️ NOWA ARCHITEKTURA

### 1. **Unified Editor Page** `/editor`
```html
<!-- templates/editor.html (nowy, lepszy) -->
- Identyczny layout jak obecny upload.html
- Universal data loading (upload, dropzone, existing invoice)
- Jeden sposób preview
- Jeden sposób zapisu
```

### 2. **Data Sources** (3 sposoby ładowania)
```python
# A. Manual Upload
POST /upload → processing → redirect /editor?source=upload&id=xyz

# B. Dropzone Processing  
folder watcher → auto-processing → /editor?source=dropzone&id=xyz

# C. Edit Existing (bonus)
GET /edit/123 → redirect /editor?source=edit&id=123
```

### 3. **Universal Data API**
```python
GET /api/editor-data?source={upload|dropzone|edit}&id={xyz}
→ Zwraca standardowy format niezależnie od źródła
```

## 🎯 IMPLEMENTACJA

### ETAP 1: Unified Editor (2h)
```bash
# 1. Skopiuj upload.html → editor.html
cp templates/upload.html templates/editor.html

# 2. Uprość upload.html → tylko upload area
# 3. Dodaj universal route
@main_bp.route('/editor')
def unified_editor():

# 4. Standardowy format danych
{
  "data": { /* invoice data */ },
  "preview_file": "preview_xyz.pdf",
  "source": "upload|dropzone|edit",
  "metadata": { /* extra info */ }
}
```

### ETAP 2: Folder Wrzutowy (1h)
```python
# utils/dropzone_watcher.py
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class DropzoneHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_file and event.src_path.endswith('.pdf'):
            # Auto-process like manual upload
            process_and_redirect_to_editor(event.src_path)
```

### ETAP 3: Clean Routes (30min)
```python
# Upload tylko robi upload i redirect
@main_bp.route('/upload', methods=['POST'])
def upload_only():
    # Process file
    # Redirect to /editor?source=upload&id=xyz
    
# Editor obsługuje wszystko
@main_bp.route('/editor')  
def unified_editor():
    # Universal editor for all sources
```

## 📁 STRUKTURA PLIKÓW

### Nowe pliki:
```
templates/
├── editor.html          # NOWY - unified editor
├── upload.html           # UPROSZCZONY - tylko upload area
└── upload_legacy.html    # BACKUP obecnej wersji

blueprints/
├── editor.py             # NOWY - unified editor logic
└── main.py               # UPROSZCZONY - tylko upload

utils/
├── dropzone_watcher.py   # NOWY - folder monitoring
└── editor_data.py        # NOWY - universal data loading
```

### Preview System - JEDEN SPOSÓB:
```python
# ZAWSZE preview_file z uploads/
def create_preview(temp_path):
    filename = f"preview_{timestamp}_{basename}"
    shutil.copy2(temp_path, f"uploads/{filename}")
    return filename

# JavaScript - JEDNA linijka
currentPreviewFile = data.preview_file;  // TYLKO TO!
```

## ✅ BENEFITS

### 🎯 Folder Wrzutowy:
- Drop PDF → auto-process → notification "Nowa faktura czeka"
- Klik → /editor?source=dropzone&id=xyz
- Identyczny UX jak manual upload

### 🧹 Uproszenie:
- 1 sposób preview zamiast 3
- 1 sposób zapisu zamiast 2  
- 1 sposób ładowania danych
- Łatwiejsze debugowanie

### 🔄 Rozszerzalność:
- Edit existing: `/editor?source=edit&id=123`
- Batch processing: `/editor?source=batch&id=xyz`
- API import: `/editor?source=api&id=xyz`

## 🚀 QUICK START

Chcesz żebym zaczął od:

1. **ETAP 1** - Unified Editor (najpierw lokalnie)
2. **ETAP 2** - Folder Wrzutowy 
3. **ETAP 3** - Clean Routes

Czy masz inne pomysły?
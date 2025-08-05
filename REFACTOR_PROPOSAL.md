# 🔧 Propozycja refaktoringu - Jeden sposób preview

## Problem obecny
```javascript
// 3 różne źródła preview - CHAOS!
if (result.preview_file) {           // uploads/preview_*.pdf
    currentPreviewFile = result.preview_file;
} else if (result.temp_files) {      // /var/tmp/upload_*.pdf
    currentPreviewFile = result.temp_files[0];
} else if (data.temp_file_path) {    // z formularza
    currentPreviewFile = data.temp_file_path;
}
```

## Rozwiązanie proste - TYLKO preview_file

### Backend (main.py)
```python
# ZAWSZE rób kopię do uploads i ZAWSZE zwracaj preview_file
def process_upload():
    # 1. OCR + AI processing
    temp_path = "/var/tmp/upload_xyz.pdf"
    
    # 2. ZAWSZE kopiuj do uploads (nie conditional!)
    preview_filename = f"preview_{timestamp}_{basename}"
    preview_path = os.path.join(UPLOAD_FOLDER, preview_filename)
    shutil.copy2(temp_path, preview_path)
    
    # 3. ZAWSZE zwracaj preview_file
    result['preview_file'] = preview_filename  # TYLKO TO!
    # NIE ZWRACAJ: temp_files, temp_file_path
    
    return result
```

### Frontend (script.js)
```javascript
// JEDNA linijka zamiast 10!
function setPreviewFile(result) {
    currentPreviewFile = result.preview_file || null;
    console.log('📄 Preview file:', currentPreviewFile);
}
```

### Korzyści:
- ✅ Jeden sposób = mniej błędów
- ✅ Zawsze ten sam typ pliku (preview_*.pdf)
- ✅ Zawsze w tym samym folderze (uploads/)
- ✅ Łatwiejsze debugowanie
- ✅ Prostszy kod

## Alternatywa - Smart wrapper

### utils/preview_manager.py
```python
class PreviewManager:
    @staticmethod
    def create_preview(temp_file_path):
        """Jeden punkt tworzenia preview"""
        timestamp = int(time.time())
        filename = f"preview_{timestamp}_{os.path.basename(temp_file_path)}"
        preview_path = os.path.join(UPLOAD_FOLDER, filename)
        shutil.copy2(temp_file_path, preview_path)
        return filename
    
    @staticmethod
    def get_preview_url(preview_filename):
        """Jeden punkt tworzenia URL"""
        return f"/preview/{preview_filename}"
```

### Użycie:
```python
# W main.py - JEDEN sposób
from utils.preview_manager import PreviewManager

def upload_progress():
    # ... OCR processing ...
    
    # JEDNA linijka
    result['preview_file'] = PreviewManager.create_preview(temp_path)
    
    yield json.dumps({
        "progress": 100, 
        "result": result
    })
```

## Co myślisz?

1. **Prosty refactor** - tylko preview_file (20 min pracy)
2. **Smart wrapper** - klasa PreviewManager (1h pracy)
3. **Zostaw jak jest** - ale z dokumentacją

Jaki wybierasz?
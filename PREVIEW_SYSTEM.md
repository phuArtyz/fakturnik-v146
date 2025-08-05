# 📄 SYSTEM PREVIEW - Dokumentacja

## ⚠️ KRYTYCZNE ZALEŻNOŚCI

### Frontend (JavaScript)
```javascript
// script.js - KRYTYCZNE zmienne i funkcje
currentPreviewFile = null;  // Globalna zmienna - NIE USUWAĆ!

// Hierarchia priority (w tej kolejności):
1. result.preview_file     ← NAJWAŻNIEJSZE (pliki w uploads/)
2. result.temp_files[0]    ← Fallback (pliki w /var/tmp/)
3. null                    ← Brak preview
```

### Backend (Python)
```python
# blueprints/main.py - Generowanie preview
result['preview_file'] = preview_filename    # Do uploads/ folder
result['temp_files'] = [temp_filename]       # Pełne ścieżki /var/tmp/

# Autoryzacja (app.py)
request.path.startswith("/preview/")  # MUSI być w wyjątkach auth!
```

## 🚫 NIGDY NIE USUWAJ

### JavaScript (script.js)
- Linię: `let currentPreviewFile = null;`
- Logikę: `if (result.preview_file) { currentPreviewFile = result.preview_file; }`
- Funkcje: `loadPreview()`, `populateForm()`

### Python (blueprints/main.py)
- Kopiowanie do uploads: `shutil.copy2(temp_filename, preview_path)`
- Ustawianie: `result['preview_file'] = preview_filename`
- Route: `@main_bp.route('/preview/<path:filename>')`

### HTML (templates/upload.html)
- Input: `<input type="hidden" id="temp_file_path">`
- Iframe container: `<div id="previewContainer">`

## 🔍 DEBUGOWANIE

### Sprawdź w konsoli:
```javascript
console.log('currentPreviewFile:', currentPreviewFile);
console.log('result.preview_file:', result.preview_file);
console.log('result.temp_files:', result.temp_files);
```

### Sprawdź w logach serwera:
```bash
journalctl -u faktury-app.service -n 20 | grep "📤 Preview file"
ls -la uploads/preview_*
```

## 🎯 TYPOWE PROBLEMY

| Problem | Przyczyna | Rozwiązanie |
|---------|-----------|-------------|
| 404 preview | Brak `/preview/` w auth exceptions | Dodaj do app.py |
| 302 redirect | Preview wymaga logowania | Sprawdź check_auth() |
| Pełna ścieżka /var/tmp | JavaScript używa temp_files zamiast preview_file | Sprawdź priorytet w script.js |
| "NAPRAWKA" | Ktoś dodał nadpisanie currentPreviewFile | Usuń nadpisanie w populateForm |

## 📝 BEZPIECZNE ZMIANY

### ✅ Można zmieniać:
- Wygląd CSS preview
- Teksty komunikatów
- Logowanie (console.log)
- Walidację danych

### ❌ NIE ZMIENIAJ:
- Kolejności if/else w ustawianiu currentPreviewFile
- Nazw pól: preview_file, temp_files, temp_file_path
- Route'ów autoryzacji
- Kopiowania plików do uploads/

## 🔄 BACKUP PRZED ZMIANAMI

```bash
# Zawsze przed edycją:
cp static/script.js static/script.js.backup_$(date +%Y%m%d_%H%M%S)
cp blueprints/main.py blueprints/main.py.backup_$(date +%Y%m%d_%H%M%S)
```
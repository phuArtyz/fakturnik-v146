# 🐛 DEBUGGING GUIDE - Faktury App

## 🚨 EMERGENCY FIXES

### Preview nie działa (Internal Server Error)
```bash
# 1. Sprawdź logi
journalctl -u faktury-app.service -n 20 | grep ERROR

# 2. Sprawdź autoryzację
grep -n "preview" /opt/faktury-app/app.py
# MUSI być: request.path.startswith("/preview/")

# 3. Sprawdź pliki
ls -la /opt/faktury-app/uploads/preview_*
```

### Upload się zawiesza
```bash
# 1. Sprawdź składnię JavaScript
# Otwórz konsolę przeglądarki (F12) - sprawdź błędy

# 2. Sprawdź uprawnienia
chown -R faktury:faktury /opt/faktury-app/uploads/

# 3. Restart
systemctl restart faktury-app
```

### Modal zamiast inline (potwierdzenie email)
```bash
# 1. Sprawdź czy modal HTML został usunięty
grep -n "potwierdzenieModal" /opt/faktury-app/templates/upload.html
# Powinno być: (brak wyników)

# 2. Sprawdź kontener email
grep -A 5 "potwierdzenieEmailContainer" /opt/faktury-app/templates/upload.html
# Powinien być inline pod checkboxem
```

## 🔍 TYPOWE BŁĘDY I ROZWIĄZANIA

| Objaw | Sprawdź | Napraw |
|-------|---------|---------|
| "currentPreviewFile is null" | Konsola JS | Sprawdź result.preview_file w response |
| 404 preview | Logi serwera | Dodaj /preview/ do auth exceptions |
| Upload 500 error | Logi backend | Sprawdź uprawnienia uploads/ |
| Form się nie ładuje | Konsola JS | Sprawdź składnię JS (brakujące } ) |
| Modal się otwiera | HTML template | Usuń modal HTML i funkcję savePotwierdzenieEmail |

## 📋 CHECKLIST PRZED ZMIANAMI

```bash
# 1. Backup
cp static/script.js static/script.js.backup_$(date +%Y%m%d_%H%M%S)
cp templates/upload.html templates/upload.html.backup_$(date +%Y%m%d_%H%M%S)

# 2. Test składni JS (jeśli zmieniasz JS)
node -c static/script.js

# 3. Test restart
systemctl restart faktury-app
journalctl -u faktury-app.service -n 5

# 4. Test funkcjonalności
# - Upload PDF
# - Preview działa
# - Formularz się ładuje
# - Checkbox email działa inline
```

## 🎯 QUICK DIAGNOSTICS

### JavaScript Debug
```javascript
// Dodaj do konsoli:
console.log('currentPreviewFile:', currentPreviewFile);
console.log('currentInvoiceData:', currentInvoiceData);

// Sprawdź response z backendu:
// W Network tab w DevTools -> XHR -> upload_progress
```

### Backend Debug
```bash
# Logi preview
journalctl -u faktury-app.service -f | grep preview

# Pliki uploads
ls -lat /opt/faktury-app/uploads/ | head -10

# Status serwisu
systemctl status faktury-app
```

## 🚑 EMERGENCY RESTORE

### Przywróć działający backup
```bash
cd /opt/faktury-app

# Ostatni działający backup upload.html
cp templates/upload.html.backup_inline_working_* templates/upload.html

# Ostatni działający backup script.js  
cp static/script.js.backup_20250803_* static/script.js

# Restart
systemctl restart faktury-app
```

### Z pełnego backup
```bash
cd /opt/faktury-app
ls -la /opt/backups/*tar.gz | tail -5

# Przywróć tylko templates i static
tar -xzf /opt/backups/LATEST_WORKING.tar.gz ./templates/ ./static/
systemctl restart faktury-app
```

## 🔧 SAFE DEVELOPMENT

### Zawsze testuj na kopii
```bash
# 1. Backup systemu
tar -czf /opt/backups/before-changes-$(date +%Y%m%d_%H%M%S).tar.gz .

# 2. Zmiana w dev mode
cp upload.html upload_dev.html
# Edytuj upload_dev.html

# 3. Test 
mv upload.html upload_prod_backup.html
mv upload_dev.html upload.html
systemctl restart faktury-app

# 4. Jeśli działa -> commit, jeśli nie -> restore
mv upload_prod_backup.html upload.html
```
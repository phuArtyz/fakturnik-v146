# Dropzone Workflow - Wszystkie Fixy i Rozwiązania

## Data: 2025-08-03
## Sesja: Kompleksowe naprawy dropzone workflow

---

## ❌ PROBLEMY ZIDENTYFIKOWANE I ROZWIĄZANE

### 1. **Kolumna M (potwierdzenie) w Google Sheets**
**Problem:** Kolumna M zawierała `termin_platnosci` zamiast `potwierdzenie`  
**Rozwiązanie:**  
- **Plik:** `/opt/faktury-app/services/google_sheets.py`
- **Zmiana:** Przesunięto `termin_platnosci` z kolumny M na N
- **Kolumna M:** Teraz zawiera `invoice_data.get('potwierdzenie', '')`
- **Range:** Zwiększono z `'A2:V2'` na `'A2:W2'`

### 2. **Brak drive_link w dropzone**
**Problem:** Dropzone nie generował linków do Google Drive (brak temp_file_path)  
**Rozwiązanie:**  
- **Plik:** `/opt/faktury-app/blueprints/editor.py` - funkcja `get_dropzone_data()`
- **Dodano:** `temp_file_path = data.get('preview_file', '')` 
- **Dodano:** `'temp_file_path': temp_file_path` do response_data

- **Plik:** `/opt/faktury-app/templates/editor.html` - funkcja `loadEditorData()`
- **Dodano obsługę temp_file_path:**
```javascript
// Set temp_file_path for Google Drive upload (dropzone specific)
if (result.temp_file_path) {
    const tempFileField = document.getElementById("temp_file_path");
    if (tempFileField) {
        tempFileField.value = result.temp_file_path;
        console.log("📁 Set temp_file_path for dropzone:", result.temp_file_path);
    }
}
```

### 3. **Kwoty z "zł" nie parsowały się**
**Problem:** Kwoty typu "20,47 zł" nie były konwertowane na liczby  
**Rozwiązanie:**  
- **Plik:** `/opt/faktury-app/services/openai_service.py`
- **Dodano amount parsing logic:**
```python
# 🆕 AMOUNT PARSING: Usuń "zł" i zamień przecinek na kropkę dla kwot
amount_fields = ["kwota_netto", "vat", "brutto"]
for field in amount_fields:
    if field in parsed_result and parsed_result[field]:
        # Usuń "zł", spacje i zamień przecinek na kropkę
        amount_str = str(parsed_result[field])
        amount_str = amount_str.replace(" zł", "").replace("zł", "").replace(" ", "").replace(",", ".")
        try:
            parsed_result[field] = float(amount_str)
            logger.info(f"✅ Parsed amount {field}: {parsed_result[field]}")
        except (ValueError, TypeError):
            logger.warning(f"⚠️ Failed to parse amount {field}: {amount_str}")
            parsed_result[field] = 0.0
```

### 4. **AI wyciągał nasz NIP zamiast sprzedawcy**
**Problem:** OpenAI service nie miał filtrowania naszego firmowego NIP  
**Rozwiązanie:**  
- **Plik:** `/opt/faktury-app/services/openai_service.py`
- **Dodano NIP filtering (jak w Google AI service):**
```python
# 🚫 KRYTYCZNE: Lista naszych NIP-ów (NIGDY nie używać jako NIP sprzedawcy)
OUR_NIPS = ["9552406035", "955-240-60-35", "955 240 60 35"]

# Sprawdź czy to nie nasz NIP
nip_clean = parsed_result["nip"]
is_our_nip = any(nip_clean == our_nip.replace("-", "").replace(" ", "") for our_nip in OUR_NIPS)

if is_our_nip:
    logger.warning(f"🚫 ODRZUCAM OpenAI NIP - to NASZ NIP: {nip_clean}")
    parsed_result["nip"] = "Do uzupełnienia"
else:
    logger.info(f"✅ OpenAI NIP sprzedawcy OK: {nip_clean}")
```

### 5. **Brak przedmiot i data_dodania**
**Problem:** AI nie wypełniał przedmiotu i daty dodania  
**Rozwiązanie:**  
- **Plik:** `/opt/faktury-app/services/openai_service.py`
- **Dodano auto-generation:**
```python
# 🆕 AUTO-SET: Dodaj data_dodania jako bieżącą datę
from datetime import datetime
parsed_result['data_dodania'] = datetime.now().strftime('%Y-%m-%d')

# 🆕 FALLBACK: Jeśli przedmiot jest pusty, użyj domyślnego
if not parsed_result.get('przedmiot') or len(str(parsed_result.get('przedmiot', '')).strip()) < 3:
    parsed_result['przedmiot'] = 'Usługi/towary'
    logger.info(f"✅ OpenAI fallback: przedmiot = 'Usługi/towary'")
```

### 6. **JavaScript syntax error - "Missing catch or finally"**
**Problem:** Malformed JavaScript w editor.html  
**Rozwiązanie:**  
- **Plik:** `/opt/faktury-app/templates/editor.html`
- **Problem:** Kod folder link był poza proper block structure
- **Fix:** Przywrócono z backup i dodano proper temp_file_path handling
- **Usunięto:** Malformed 'n' characters z sed commands

### 7. **Preview nie działał po usunięciu cache**
**Problem:** Po usunięciu cache Tigers invoice nie miał temp file dla preview  
**Rozwiązanie:**  
- **Przeniesiono plik z processing do inbox** dla reprocessing
- **System automatycznie przetworzył** z wszystkimi fixami

### 8. **Rozbieżność: 5 plików w cache vs 4 w Google Drive**
**Problem:** Cache zawierał nieaktualny wpis dla przeniesionego pliku  
**Rozwiązanie:**  
- **Usunięto** nieistniejący plik `1gu0OaFr...` z cache
- **Zsynchronizowano** aplikację z rzeczywistym stanem Google Drive

---

## 🔧 KLUCZOWE PLIKI ZMODYFIKOWANE

### 1. `/opt/faktury-app/services/openai_service.py`
- ✅ Amount parsing (zł → liczby)
- ✅ NIP filtering (odrzuca nasz NIP)
- ✅ Auto data_dodania
- ✅ Fallback przedmiot

### 2. `/opt/faktury-app/services/google_sheets.py`
- ✅ Kolumna M = potwierdzenie
- ✅ Kolumna N = termin_platnosci  
- ✅ Range: A2:W2

### 3. `/opt/faktury-app/blueprints/editor.py`
- ✅ temp_file_path w dropzone response

### 4. `/opt/faktury-app/templates/editor.html`
- ✅ temp_file_path handling w JavaScript
- ✅ Fixed JavaScript syntax errors

---

## 🎯 WORKFLOW DROPZONE - STAN KOŃCOWY

### Proces przetwarzania:
1. **Plik w inbox** → przenoszony do processing
2. **OCR + AI analysis** → wyciąganie danych (OpenAI + Google AI)
3. **Session storage** → dane dostępne w editorze
4. **Manual review** → użytkownik weryfikuje/poprawia dane
5. **Save + finalization** → zapis do bazy + Google Sheets + Google Drive upload
6. **File movement** → processing → processed z proper naming

### Wszystkie funkcje działają:
- ✅ **Preview PDF** - iframe loading
- ✅ **Form population** - wszystkie pola wypełnione
- ✅ **Amount parsing** - kwoty jako liczby
- ✅ **NIP validation** - tylko seller's NIP
- ✅ **Google Sheets** - proper column mapping
- ✅ **Google Drive** - links generated correctly
- ✅ **Database** - all data saved with drive_link

---

## 🚨 KLUCZOWE UWAGI

### Server Configuration:
- **Production:** Gunicorn z app.py (nie main.py)
- **Service:** `sudo systemctl restart faktury-app`
- **Logs:** `/var/log/faktury-access.log`, `/var/log/faktury-error.log`

### Cache Management:
- **Dropzone cache:** `/opt/faktury-app/uploads/dropzone_processed.json`
- **Temp files:** `/tmp/dropzone_*.pdf`
- **Wyczyść cache** gdy pliki są przenoszone ręcznie

### Testing:
- **Manual inbox workflow** najlepsze dla testing
- **Cache cleanup** przed retesting
- **System restart** po każdej zmianie kodu

---

## 📊 PERFORMANCE NOTES

### Dropzone vs Upload timing:
- **Upload:** Fast (direct processing)
- **Dropzone:** Slower (additional finalization steps)
  - Save to database + Google Sheets
  - Google Drive upload with naming
  - File movement processing→processed
  - Database drive_link update

To jest **normalne zachowanie** - dropzone ma więcej kroków.

---

## ✅ VERIFICATION CHECKLIST

Dropzone workflow **PEŁNI SPRAWNY** gdy:
- [ ] Preview PDF loading correctly
- [ ] Form fields populated (kontrahent, kwoty, przedmiot, etc.)
- [ ] Amounts as numbers (not "20,47 zł" strings)  
- [ ] NIP field contains seller's NIP (not our company NIP)
- [ ] Save takes reasonable time (~10-30 seconds)
- [ ] Google Sheets updated with correct column mapping
- [ ] Google Drive file uploaded with proper name
- [ ] Database contains drive_link
- [ ] File moved from processing to processed

**WSZYSTKIE PUNKTY ✅ ZWERYFIKOWANE 2025-08-03**

---

## 🎭 DEBUGGING TIPS

### Jeśli coś nie działa:
1. **Restart service:** `sudo systemctl restart faktury-app`
2. **Check logs:** `tail -f /var/log/faktury-error.log`
3. **Clear cache:** `rm -f /opt/faktury-app/uploads/dropzone_processed.json`
4. **Move to inbox:** Przenieś problematyczny plik do inbox
5. **Reprocess:** Trigger dropzone check

### Common Issues:
- **Preview black:** Missing temp file - move to inbox
- **Amounts as strings:** Amount parsing not applied - restart service
- **Wrong NIP:** NIP filtering not working - check OpenAI service
- **Missing data_dodania:** Auto-generation not working - check OpenAI service

---

*Dokumentacja stworzona: 2025-08-03*  
*Stan: Wszystkie fixy zastosowane i zweryfikowane*  
*Dropzone workflow: FULLY OPERATIONAL ✅*
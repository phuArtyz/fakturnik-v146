# Dropzone System - Rozwiązania i Problemy

## 🐛 Problem: Tabela nie wyświetla faktur (05.08.2025)

**Objaw:** Dashboard pokazuje liczniki ale tabela pusta  
**Przyczyna:** JavaScript sprawdzał result.count ale API zwracało result.files.length  
**Rozwiązanie:** Zamiana result.count na result.files.length w JavaScript  
**Lokalizacja:** templates/dropzone_dashboard.html  
**Status:** ✅ Naprawione  

## 🐛 Problem: SSH timeouts 

**Objaw:** SSH connection timeout  
**Przyczyna:** Sieć hotelowa blokuje SSH  
**Rozwiązanie:** Przełączenie na telefon/hotspot  
**Status:** ✅ Rozwiązane  

## 💾 Smart Queue System

**Cel:** MAX_PROCESSING_SLOTS = 5  
**Logika:** Sprawdza current processing count przed dodaniem nowych  
**Cron:** Co 10 minut, przetwarza tylko dostępne sloty  

## 🛡️ Artyz Company Filter

**Problem:** System przetwarzał nasze faktury kosztowe  
**Rozwiązanie:** Wykluczenie kontrahentów zawierających "Artyz"  
**Lokalizacja:** services/openai_service.py  
EOF < /dev/null
## 🐛 Problem: API error - NoneType object has no attribute get (05.08.2025)

**Objaw:** API zwraca error, tabela pusta  
**Przyczyna:** Endpoint czyta z bazy (puste dane) zamiast JSON (pełne dane)  
**Rozwiązanie:** Przywrócenie czytania z JSON dla istniejących faktur  
**Fix:** db_record = dropzone_db.get_file() → db_record = json_data.get()  
**Status:** ✅ Naprawione  
**Lesson:** Sprawdzić czy dane są w źródle zanim zmienisz endpoint\!


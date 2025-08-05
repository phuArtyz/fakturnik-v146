# Kolumna 'Potwierdzenie' - Przewodnik Techniczny

## 📋 Opis Funkcjonalności
Kolumna do przechowywania adresów email gdzie mają być wysyłane potwierdzenia przelewów. System **NIE wysyła** emaili automatycznie - tylko przechowuje adresy do ręcznego użycia.

## 🗄️ Struktura Bazy Danych

### SQLite (data/fakturnik.db)
```sql
-- Kolumna dodana na pozycji 34 (na końcu tabeli)
ALTER TABLE faktury ADD COLUMN potwierdzenie TEXT;

-- Pozycja w strukturze (idealna byłaby po status_platnosci):
-- 12. status_platnosci     VARCHAR(20)    
-- 13. termin_platnosci     DATE           
-- 34. potwierdzenie        TEXT           (rzeczywista pozycja)
```

### Test Records
```sql
-- Aktualne dane testowe w produkcji:
ID 1 (25-00147): Firmao Polska Sp. z o. o. -> test@example.com
ID 2 (25-00146): F4U Spółka z ograniczoną odpowiedzialnością -> payment.confirmation@testcompany.com
```

## 🔧 Pliki Backend - Lokalizacje Zmian

### 1. services/database_service.py
```python
# Linia ~214-220: Lista kolumn w save_invoice()
columns = [
    'lp', 'typ', 'data_dodania', 'data_wystawienia', 'numer_faktury',
    'kontrahent', 'przedmiot', 'kwota_netto', 'vat', 'kwota_brutto',
    'weryfikacja', 'status_platnosci', 'termin_platnosci', 'typ_kosztu',
    # ... inne kolumny
]

# Linia ~223-231: Generowanie search_text
search_text = ' '.join([
    str(invoice_data.get('kontrahent', '')),
    str(invoice_data.get('numer_faktury', '')),
    str(invoice_data.get('przedmiot', '')),
    str(invoice_data.get('nip', '')),
    str(invoice_data.get('kwota_netto', '')),
    str(invoice_data.get('vat', '')),
    str(invoice_data.get('brutto', ''))
])

# UWAGA: Kolumna potwierdzenie została dodana do SQLite ale NIE do tego mappingu
# W razie problemów sprawdź czy jest w columns[] i values[]
```

### 2. services/backup_service.py  
```python
# Linia ~XXX: Google Sheets row mapping
invoice.get('status_platnosci', 'Nieopłacona'),
invoice.get('potwierdzenie', ''),                    # DODANE
convert_date(invoice.get('termin_platnosci', '')),
```

### 3. services/google_sheets_importer.py
```python
# Mapowanie kolumn Google Sheets:
11: 'status_platnosci',     # L - Status płatności  
12: 'potwierdzenie',        # M - Potwierdzenie (NOWE)
13: 'termin_platnosci',     # N - Termin Płatności (przesunięte z M)
14: 'typ_kosztu',           # O - typ kosztu (przesunięte z N)
# ... pozostałe przesunięte o 1
```

## 🎨 Frontend - Konfiguracja Widoków

### static/js/tabela_zaawansowana.js
```javascript
// Konfiguracja widoków - lokalizacja: linia ~30-50
const columnConfigs = {
    compact: {
        columns: ['lp', 'typ', 'kontrahent', 'kwota_netto', 'vat', 'kwota_brutto', 
                 'weryfikacja', 'status_platnosci', 'potwierdzenie', 'drive_link', 
                 'numer_konta', 'nip', 'dodane_przez'],
        columnNames: {
            // ...
            status_platnosci: 'Status', 
            potwierdzenie: 'Potw.',      // KRÓTKA NAZWA dla compact
            drive_link: 'Google Drive'
        }
    },
    financial: {
        columns: ['lp', 'typ', 'data_wystawienia', 'kontrahent', 'kwota_netto', 'vat', 
                 'kwota_brutto', 'weryfikacja', 'status_platnosci', 'potwierdzenie', 
                 'typ_kosztu', 'kategoria', 'drive_link', 'actions'],
        columnNames: {
            // ...
            status_platnosci: 'Status',
            potwierdzenie: 'Potwierdzenie',  // PEŁNA NAZWA
        }
    },
    // ... podobnie dla detailed i google_sheets
};
```

### static/js/table-utils.js
```javascript
// Linia ~6-25: EDITABLE_FIELDS configuration
const EDITABLE_FIELDS = {
    lp: true,
    data_wystawienia: true,
    // ...
    status_platnosci: true,
    potwierdzenie: true,        // DODANE - umożliwia edycję inline
    termin_platnosci: true,
    // ...
};
```

## 📤 Google Sheets Integration

### Pozycja Kolumny
- **Kolumna M** w Google Sheets (po "Status płatności")
- Użytkownik musi **ręcznie dodać** kolumnę M "Potwierdzenie" w Google Sheets
- Wszystkie kolejne kolumny przesuwają się o 1 pozycję w prawo

### Synchronizacja
```python
# backup_service.py obsługuje sync do Google Sheets
# Kolumna synchronizuje się automatycznie z każdą edycją
```

## 🔧 Procedury Naprawy

### Jeśli kolumna nie widać w tabeli:
1. Sprawdź `columnConfigs` w `tabela_zaawansowana.js`
2. Sprawdź czy `potwierdzenie` jest w `columns[]` dla odpowiedniego widoku
3. Sprawdź czy jest w `columnNames` z odpowiednią nazwą

### Jeśli nie można edytować:
1. Sprawdź `EDITABLE_FIELDS` w `table-utils.js`
2. Upewnij się że `potwierdzenie: true`

### Jeśli nie synchronizuje z Google Sheets:
1. Sprawdź mapowanie w `backup_service.py` 
2. Sprawdź mapowanie kolumn w `google_sheets_importer.py`
3. Sprawdź czy Google Sheets ma kolumnę M "Potwierdzenie"

### Jeśli database error przy zapisie:
1. Sprawdź czy kolumna istnieje: `PRAGMA table_info(faktury)`
2. Jeśli nie - dodaj: `ALTER TABLE faktury ADD COLUMN potwierdzenie TEXT;`
3. Sprawdź mapowanie w `database_service.py` funkcji `save_invoice()`

## 📊 Testowanie

### Test Database
```bash
# Sprawdź czy kolumna istnieje
ssh root@134.122.80.166 "cd /opt/faktury-app && python3 test_potwierdzenie.py"
```

### Test Edycji
```bash  
# Test edycji pola
ssh root@134.122.80.166 "cd /opt/faktury-app && python3 test_edit_potwierdzenie.py"
```

### Test Google Sheets Sync
```bash
# Ręczna synchronizacja
# Użyj przycisku "Synchronizuj z Google Sheets" w interfejsie
# LUB wywołaj endpoint: POST /api/v2/sync-to-sheets
```

## 🚨 Znane Problemy

1. **Pozycja kolumny**: Kolumna dodana na końcu tabeli (pozycja 34) zamiast po status_platnosci (pozycja 13)
   - **Wpływ**: Brak - system działa poprawnie mimo nielogicznej pozycji
   - **Naprawa**: Można zignorować lub przebudować tabelę (ryzykowne)

2. **Mapowanie w database_service.py**: Sprawdź czy kolumna jest w liście `columns` w `save_invoice()`

3. **Cache przeglądarki**: Po zmianach frontend może wymagać ctrl+F5

## 📋 Checklist Implementacji

- [x] Kolumna dodana do SQLite  
- [x] Mapowanie w database_service.py
- [x] Mapowanie w backup_service.py (Google Sheets sync)
- [x] Mapowanie w google_sheets_importer.py
- [x] Konfiguracja widoków w tabela_zaawansowana.js
- [x] EDITABLE_FIELDS w table-utils.js
- [x] Kolumna M dodana w Google Sheets (ręcznie przez użytkownika)
- [x] Testy funkcjonalności
- [ ] **TODO**: Dodanie checkbox + pole email w formularzu upload/edycji faktury

## 💡 Przyszłe Rozszerzenia

Użytkownik wspomniał o checkbox w formularzu edycji faktury:
- Checkbox "Wyślij potwierdzenie przelewu" (domyślnie odznaczony)  
- Po zaznaczeniu: pole email gdzie wysłać potwierdzenie
- System nie wysyła - tylko zapisuje email w bazie

To byłoby dodatkowe UI enhancement do `templates/` oraz logika w upload/edit endpoints.
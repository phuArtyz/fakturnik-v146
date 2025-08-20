# Raport Duplikatów Lokali - Plan Czyszczenia

## 🚨 Zidentyfikowane Duplikaty

### 1. Gdańsk, Chrobrego 76
- **ID 4**: "Gdańsk, Chrobrego 76" (2025-08-15 10:27:08) - 2 sale
- **ID 31**: "Artyz Gdańsk" (2025-08-15 11:08:47) - 2 sale
- **Business units**: Brak powiązań

### 2. Katowice, Czerwińskiego 6  
- **ID 7**: "Katowice, Czerwińskiego 6" (2025-08-15 10:27:08) - 2 sale
- **ID 10**: "Artyz Katowice" (2025-08-15 11:08:47) - 2 sale
- **Business units**: 1 używa "Czerwińskiego 6, 40-123 Katowice"

### 3. Kraków, Os. Złotej Jesieni 7
- **ID 6**: "Kraków, Os. Złotej Jesieni 7" (2025-08-15 10:27:08) - 3 sale ⚠️
- **ID 28**: "Artyz Kraków Złotej Jesieni" (2025-08-15 11:08:47) - 2 sale ⚠️
- **Business units**: Brak bezpośrednich powiązań
- **UWAGA**: Różna liczba sal!

### 4. Poznań, Langiewicza 23
- **ID 14**: "Artyz Poznań Langiewicza 1" (2025-08-15 11:08:47) - 2 sale
- **ID 15**: "Artyz Poznań Langiewicza 2" (2025-08-15 11:08:47) - 2 sale
- **Business units**: 3 używają "Langiewicza 23, 61-502 Poznań"

### 5. Poznań, Serbska 11
- **ID 3**: "Poznań, Serbska 11" (2025-08-15 10:27:08) - 2 sale
- **ID 17**: "Artyz Poznań Serbska" (2025-08-15 11:08:47) - 2 sale
- **Business units**: 1 używa "Serbska 11, 61-696 Poznań"

### 6. Szczecin, Mieszka I 62 ⚠️ POTRÓJNY DUPLIKAT
- **ID 5**: "Szczecin, Mieszka I 62" (2025-08-15 10:27:08) - 2 sale
- **ID 20**: "Artyz Szczecin Mieszka I 1" (2025-08-15 11:08:47) - 2 sale
- **ID 21**: "Artyz Szczecin Mieszka I 2" (2025-08-15 11:08:47) - 2 sale  
- **ID 22**: "Artyz Szczecin Mieszka I 3" (2025-08-15 11:08:47) - 2 sale
- **Business units**: 4 używają "Mieszka I 62, 71-011 Szczecin"

### 7. Warszawa, Bacha 2
- **ID 2**: "Warszawa, Bacha 2" (2025-08-15 10:27:08) - 14 sal ⚠️
- **ID 25**: "Artyz Warszawa Bacha" (2025-08-15 11:08:47) - 2 sale ⚠️
- **Business units**: 1 używa "Bacha 2, 02-743 Warszawa"
- **UWAGA**: Ogromna różnica w liczbie sal (14 vs 2)!

## 🔍 Problemy do Rozwiązania

### 1. Inconsistency w nazewnictwie
- Stare wpisy: "Miasto, Ulica X"
- Nowe wpisy: "Artyz Miasto" lub "Artyz Miasto Ulica"
- Business units: "Ulica X, kod-pocztowy Miasto"

### 2. Różnice w liczbie sal
- **Kraków**: 3 vs 2 sale
- **Warszawa**: 14 vs 2 sale - może to być błąd danych?

### 3. Brak foreign key powiązań
- Business units łączą się z lokalizacjami po nazwie, nie po ID
- Różne formaty nazw powodują brak powiązań

## 📋 Plan Akcji

### Faza 1: Analiza używanych lokali
1. ✅ Zidentyfikować które lokale są aktywnie używane przez business units
2. ✅ Sprawdzić which format nazw jest najpopularniejszy
3. ✅ Zidentyfikować główne rekordy do zachowania

### Faza 2: Bezpieczne czyszczenie  
1. **Zachować starsze rekordy** (created_at wcześniejszy) jako główne
2. **Przenieść business units** na główne rekordy
3. **Usunąć duplikaty** po przeniesieniu powiązań
4. **Znormalizować nazwy** w business_units

### Faza 3: Weryfikacja
1. Sprawdzić czy wszystkie business units mają poprawne powiązania
2. Zweryfikować liczby sal z rzeczywistością
3. Przetestować działanie systemu

## ⚠️ ZALECENIA

### Natychmiastowe działania:
1. **NIE USUWAĆ** duplikatów bez migracji business_units
2. **SPRAWDZIĆ** liczby sal w Krakowie i Warszawie z rzeczywistością
3. **STWORZYĆ BACKUP** przed czyszczeniem

### Długoterminowe rozwiązania:
1. Dodać foreign key constraints
2. Zunifikować format nazwisk lokali
3. Dodać walidację przy dodawaniu nowych lokali
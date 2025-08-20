# PLAN SYSTEMATYZACJI LOKALI - Fakturnik v1.45.26

## 🎯 AKTUALNY STAN SYSTEMU (26 lokali aktywnych)

### Tabele z lokalizacjami:
- **`locations`** (główna): 23 lokale - **UŻYWANE W KOSZTACH I BUSINESS UNITS**
- **`locations_new`**: 36 lokali - **DUPLIKATY, UŻYWANE TYLKO W UI**
- **`locations_enhanced`**: 4 lokale testowe
- **`agent_locations`**: 20 przypisań

### 🚨 KRYTYCZNE POWIĄZANIA Z KOSZTAMI

**TOP 10 lokali według liczby faktur (tabela `locations`):**
1. **CENTRALA** (ID: 78) - 125 aktywnych faktur, 275,406 zł
2. **Poznań, Serbska 11** (ID: 87) - 25 faktur, 51,559 zł ⚠️ DUPLIKAT
3. **Szczecin, Mieszka I 62** (ID: 90) - 19 faktur, 49,892 zł ⚠️ DUPLIKAT  
4. **Gdańsk, Chrobrego 76** (ID: 97) - 19 faktur, 24,573 zł ⚠️ DUPLIKAT
5. **Radom, Kazimierza Kelles-Krauza 34C** (ID: 98) - 15 faktur, 29,929 zł
6. **Kraków, Os. Złotej Jesieni 7** (ID: 96) - 14 faktur, 36,851 zł ⚠️ DUPLIKAT
7. **Warszawa, Bacha 2** (ID: 93) - 11 faktur, 60,027 zł ⚠️ DUPLIKAT
8. **Warszawa, Tarnowiecka 13** (ID: 92) - 11 faktur, 30,977 zł
9. **Katowice, Czerwińskiego 6** (ID: 81) - 9 faktur, 8,316 zł ⚠️ DUPLIKAT
10. **Częstochowa, Obrońców Poczty Gdańskiej 8** (ID: 99) - 6 faktur, 10,435 zł

### 🏢 POWIĄZANIA Z BUSINESS UNITS

**TOP lokale według business units:**
1. **Mieszka I 62, 71-011 Szczecin** - 4 business units, 14 sal ⚠️ DUPLIKAT
2. **Langiewicza 23, 61-502 Poznań** - 3 business units, 7 sal ⚠️ DUPLIKAT
3. **Miodowa 191, 71-497 Szczecin** - 2 business units, 5 sal
4. **Bydgoszcz, Fordońska 199** - 2 business units, 3 sale
5. **Felczaka 20, 71-417 Szczecin** - 2 business units, 3 sale

## ⚠️ IDENTYFIKACJA PROBLEMÓW

### 1. RÓŻNE FORMATY NAZW LOKALI
- **Tabela `locations`**: "Miasto, Ulica X"
- **Tabela `business_units`**: "Ulica X, kod-pocztowy Miasto"  
- **Tabela `locations_new`**: "Artyz Miasto" lub "Miasto, Ulica X"

### 2. DUPLIKATY MIĘDZY TABELAMI
**Lokale z fakturami w `locations` I duplikatami w `locations_new`:**

| Lokal główny (locations) | ID | Faktury | Duplikaty w locations_new |
|-------------------------|----|---------|-----------------------|
| Szczecin, Mieszka I 62 | 90 | 19 | 4x (ID: 5,20,21,22) ⚠️ |
| Poznań, Serbska 11 | 87 | 25 | 2x (ID: 3,17) |
| Gdańsk, Chrobrego 76 | 97 | 19 | 2x (ID: 4,31) |
| Kraków, Os. Złotej Jesieni 7 | 96 | 14 | 2x (ID: 6,28) |
| Warszawa, Bacha 2 | 93 | 11 | 2x (ID: 2,25) |
| Katowice, Czerwińskiego 6 | 81 | 9 | 2x (ID: 7,10) |

### 3. BUSINESS UNITS Z NIEPASUJĄCYMI NAZWAMI
Business units używają formatów niewystępujących w żadnej tabeli lokali.

## 📋 PLAN DZIAŁANIA KROK PO KROK

### 🛡️ ETAP 1: ZABEZPIECZENIA (PRZED JAKIMIKOLWIEK ZMIANAMI)

```bash
# 1.1 Backup lokalnej bazy
cd "/Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean"
cp data/fakturnik.db "data/backup_before_cleanup_$(date +%Y%m%d_%H%M%S).db"

# 1.2 Backup produkcyjnej bazy (KLUCZOWE!)
ssh root@134.122.80.166 "cd /opt/faktury-app && cp data/fakturnik.db data/backup_before_cleanup_$(date +%Y%m%d_%H%M%S).db"
```

### 🔍 ETAP 2: ANALIZA PRODUKCJI

```bash
# 2.1 Pobranie bazy produkcyjnej do analizy
scp root@134.122.80.166:/opt/faktury-app/data/fakturnik.db ./data/production_analysis.db

# 2.2 Analiza faktur na produkcji
sqlite3 data/production_analysis.db "
SELECT 
    l.nazwa, l.id, 
    COUNT(f.id) as faktury,
    ROUND(SUM(f.kwota_netto), 2) as suma_netto
FROM locations l
LEFT JOIN faktury f ON f.location_id = l.id  
WHERE l.deleted_at IS NULL AND f.deleted_at IS NULL
GROUP BY l.id 
HAVING faktury > 0
ORDER BY faktury DESC;"

# 2.3 Analiza business units na produkcji  
sqlite3 data/production_analysis.db "
SELECT location_name, COUNT(*) as business_units
FROM business_units 
WHERE deleted_at IS NULL 
GROUP BY location_name 
ORDER BY business_units DESC;"
```

### 🧹 ETAP 3: BEZPIECZNE CZYSZCZENIE (TYLKO locations_new)

**⚠️ NIGDY NIE RUSZAMY TABELI `locations` - MA POWIĄZANIA FK!**

```sql
-- 3.1 Usunięcie duplikatów z locations_new (BEZPIECZNE)
-- Zachowujemy najstarsze rekordy (wcześniejszy created_at)

-- Szczecin Mieszka I - zachowaj ID 5, usuń 20,21,22
DELETE FROM locations_new WHERE id IN (20,21,22);

-- Poznań Serbska - zachowaj ID 3, usuń 17  
DELETE FROM locations_new WHERE id = 17;

-- Gdańsk Chrobrego - zachowaj ID 4, usuń 31
DELETE FROM locations_new WHERE id = 31;

-- Kraków Złotej Jesieni - zachowaj ID 6, usuń 28
DELETE FROM locations_new WHERE id = 28;

-- Warszawa Bacha - zachowaj ID 2, usuń 25
DELETE FROM locations_new WHERE id = 25;

-- Katowice Czerwińskiego - zachowaj ID 7, usuń 10
DELETE FROM locations_new WHERE id = 10;

-- Poznań Langiewicza - zachowaj ID 14, usuń 15 (oba nowe, zachowujemy pierwszy)
DELETE FROM locations_new WHERE id = 15;
```

### 🔄 ETAP 4: NORMALIZACJA NAZW BUSINESS UNITS

```sql
-- 4.1 Mapowanie nazw business units na standardowe nazwy z locations
UPDATE business_units SET location_name = 'Szczecin, Mieszka I 62' 
WHERE location_name = 'Mieszka I 62, 71-011 Szczecin';

UPDATE business_units SET location_name = 'Poznań, Langiewicza 23'
WHERE location_name = 'Langiewicza 23, 61-502 Poznań';

UPDATE business_units SET location_name = 'Szczecin, Miodowa 191'
WHERE location_name = 'Miodowa 191, 71-497 Szczecin';

UPDATE business_units SET location_name = 'Poznań, Serbska 11'
WHERE location_name = 'Serbska 11, 61-696 Poznań';

UPDATE business_units SET location_name = 'Warszawa, Bacha 2'
WHERE location_name = 'Bacha 2, 02-743 Warszawa';

UPDATE business_units SET location_name = 'Katowice, Czerwińskiego 6'
WHERE location_name = 'Czerwińskiego 6, 40-123 Katowice';

-- 4.2 Kontynuacja dla pozostałych...
-- [Lista kompletnych mapowań]
```

### ✅ ETAP 5: WERYFIKACJA

```sql
-- 5.1 Sprawdzenie braku duplikatów w locations_new
SELECT city, street, COUNT(*) as count 
FROM locations_new 
GROUP BY city, street 
HAVING COUNT(*) > 1;

-- 5.2 Sprawdzenie spójności powiązań
SELECT 
    COUNT(DISTINCT f.location_id) as lokale_z_fakturami,
    COUNT(DISTINCT bu.location_name) as lokale_z_business_units
FROM faktury f, business_units bu
WHERE f.deleted_at IS NULL AND bu.deleted_at IS NULL;

-- 5.3 Test integralności FK
PRAGMA foreign_key_check;
```

## 🚀 STRATEGIA WDROŻENIA NA PRODUKCJI

### A. PLAN MAINTENANCE WINDOW
1. **Czas**: 30-60 minut w godzinach nocnych
2. **Backup**: Pełny dump bazy przed rozpoczęciem
3. **Rollback**: Przygotowany skrypt przywracania

### B. KROKI WDROŻENIA
1. ✅ Backup produkcyjnej bazy danych
2. ✅ Usunięcie duplikatów z `locations_new` (bezpieczne)
3. ✅ Normalizacja nazw w `business_units`  
4. ✅ Weryfikacja spójności
5. ✅ Test funkcjonalności systemu
6. ✅ Monitoring błędów przez 24h

### C. PROCEDURA ROLLBACK
```bash
# W przypadku problemów:
ssh root@134.122.80.166 "cd /opt/faktury-app && cp data/backup_before_cleanup_*.db data/fakturnik.db"
# Restart aplikacji
ssh root@134.122.80.166 "cd /opt/faktury-app && pkill -f python3 && nohup python3 app.py > production.log 2>&1 &"
```

## 📊 PRZEWIDYWANE REZULTATY

**Po cleanup:**
- **locations_new**: ~26 unikatowych lokali (bez duplikatów)
- **locations**: bez zmian (23 lokale z fakturami)
- **business_units**: znormalizowane nazwy lokali
- **Spójność**: 100% mapowanie business units → locations

**Korzyści:**
- ✅ Eliminacja duplikatów
- ✅ Spójna nomenklatura  
- ✅ Zachowanie wszystkich powiązań FK
- ✅ Przygotowanie do future foreign key constraints

## ⚠️ OSTRZEŻENIA

1. **NIGDY nie usuwaj rekordów z tabeli `locations`** - ma aktywne powiązania FK
2. **ZAWSZE rób backup przed zmianami** na produkcji
3. **Testuj na lokalnej kopii** przed wdrożeniem
4. **Monitoruj logi** przez 24h po wdrożeniu
5. **Miej gotowy rollback plan**

---

**Status**: ✅ Plan gotowy do wdrożenia  
**Priorytet**: WYSOKI - przed dalszym rozwojem systemu  
**Czas realizacji**: 2-3 godziny (z testami)  
**Ryzyko**: NISKIE (tylko cleanup bezpiecznych tabel)
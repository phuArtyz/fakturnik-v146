# PLAN FOREIGN KEY UPGRADE - Lepsze Powiązania Lokali

## 🎯 CELE UPGRADE'U

**Zamiast powiązań przez nazwy (`location_name`):**
```
business_units.location_name = "Mieszka I 62, 71-011 Szczecin"
```

**Chcemy foreign key (`location_id`):**
```
business_units.location_id = 90 → locations.id = 90
```

## 📊 AKTUALNY STAN

### Kolumny w business_units:
- ✅ `location_id INTEGER` - **JUŻ ISTNIEJE**
- ✅ `location_name TEXT` - używana obecnie
- ✅ Częściowo wypełniona `location_id` (6/16 rekordów)

### Obecne mapowanie:
```
WYPEŁNIONE location_id:
- Mieszka I 62, 71-011 Szczecin → ID: 90 (4 business units) ✅
- Bacha 2, 02-743 Warszawa → ID: 93 (1 business unit) ✅  
- Bydgoszcz, Fordońska 199 → ID: 80 (2 business units) ✅
- Bydgoszcz (ogólnie) → ID: 79 (1 business unit) ✅
- Bydgoszcz, Huzarska 6a → ID: 79 (1 business unit) ✅
- Tarnowiecka 13, 04-133 Warszawa → ID: 92 (1 business unit) ✅

BRAKUJĄCE location_id (10 rekordów):
- Langiewicza 23, 61-502 Poznań (3 business units) → ID: 85
- Felczaka 20, 71-417 Szczecin (2 business units) → ID: 88  
- Miodowa 191, 71-497 Szczecin (2 business units) → ID: 89
- Czerwińskiego 6, 40-123 Katowice (1 business unit) → ID: 81
- Kościuszki 114, 05-120 Legionowo (1 business unit) → ID: 94
- Pachońskiego 9, 31-223 Kraków (1 business unit) → ID: 95
- Piękna 51, 60-589 Poznań (1 business unit) → ID: 86
- Serbska 11, 61-696 Poznań (1 business unit) → ID: 87
- Wierzyńskiego 7a, 70-786 Szczecin (1 business unit) → ID: 91
- Łódź (Wieniawskiego + Krzemieniecka) (1 business unit) → ID: 82
```

## 📋 PLAN UPGRADE KROK PO KROK

### 🛡️ ETAP 1: ZABEZPIECZENIA

```sql
-- 1.1 Backup tabeli business_units
CREATE TABLE business_units_backup_fk_upgrade AS 
SELECT * FROM business_units;

-- 1.2 Sprawdzenie integralności przed zmianami
SELECT 
    COUNT(*) as total_business_units,
    COUNT(location_id) as with_location_id,
    COUNT(location_name) as with_location_name
FROM business_units 
WHERE deleted_at IS NULL;
```

### 🔄 ETAP 2: MAPOWANIE BRAKUJĄCYCH LOCATION_ID

```sql
-- 2.1 Mapowanie precyzyjne (nazwa + miasto)
UPDATE business_units 
SET location_id = 85 
WHERE location_name = 'Langiewicza 23, 61-502 Poznań' AND location_id IS NULL;

UPDATE business_units 
SET location_id = 88 
WHERE location_name = 'Felczaka 20, 71-417 Szczecin' AND location_id IS NULL;

UPDATE business_units 
SET location_id = 89 
WHERE location_name = 'Miodowa 191, 71-497 Szczecin' AND location_id IS NULL;

UPDATE business_units 
SET location_id = 81 
WHERE location_name = 'Czerwińskiego 6, 40-123 Katowice' AND location_id IS NULL;

UPDATE business_units 
SET location_id = 94 
WHERE location_name = 'Kościuszki 114, 05-120 Legionowo' AND location_id IS NULL;

UPDATE business_units 
SET location_id = 95 
WHERE location_name = 'Pachońskiego 9, 31-223 Kraków' AND location_id IS NULL;

UPDATE business_units 
SET location_id = 86 
WHERE location_name = 'Piękna 51, 60-589 Poznań' AND location_id IS NULL;

UPDATE business_units 
SET location_id = 87 
WHERE location_name = 'Serbska 11, 61-696 Poznań' AND location_id IS NULL;

UPDATE business_units 
SET location_id = 91 
WHERE location_name = 'Wierzyńskiego 7a , 70-786 Szczecin' AND location_id IS NULL;

UPDATE business_units 
SET location_id = 82 
WHERE location_name = 'Łódź (Wieniawskiego + Krzemieniecka)' AND location_id IS NULL;
```

### 🔒 ETAP 3: DODANIE FOREIGN KEY CONSTRAINT

```sql
-- 3.1 Weryfikacja czy wszystkie location_id są poprawne
SELECT DISTINCT bu.location_id, l.nazwa
FROM business_units bu
LEFT JOIN locations l ON bu.location_id = l.id
WHERE bu.deleted_at IS NULL AND bu.location_id IS NOT NULL
ORDER BY bu.location_id;

-- 3.2 Sprawdzenie czy nie ma osieroconych rekordów
SELECT COUNT(*) as orphaned_business_units
FROM business_units bu
LEFT JOIN locations l ON bu.location_id = l.id
WHERE bu.deleted_at IS NULL 
  AND bu.location_id IS NOT NULL 
  AND l.id IS NULL;

-- 3.3 Dodanie foreign key constraint (wymaga odtworzenia tabeli w SQLite)
-- UWAGA: To będzie wymagało migracji - przygotujemy skrypt osobno
```

### ⚡ ETAP 4: MODERNIZACJA KODU APLIKACJI

```python
# 4.1 Zmiana w blueprints/lokale_clean.py
# Zamiast szukania po nazwie:
# WHERE bu.location_name = ?

# Używamy foreign key:
# WHERE bu.location_id = ?

# 4.2 Aktualizacja endpoint /api/agents-in-location
# Zmiana z:
cursor.execute("""
    SELECT DISTINCT a.id, a.firstName, a.lastName, a.email, a.active,
    FROM agents a
    JOIN business_units bu ON bu.agent_id = a.id
    WHERE bu.location_name = ?  # STARE
""", (address,))

# Na:
cursor.execute("""
    SELECT DISTINCT a.id, a.firstName, a.lastName, a.email, a.active,
    FROM agents a
    JOIN business_units bu ON bu.agent_id = a.id
    WHERE bu.location_id = ?  # NOWE
""", (location_id,))
```

### ✅ ETAP 5: WERYFIKACJA I TESTY

```sql
-- 5.1 Sprawdzenie kompletności mapowania
SELECT 
    COUNT(*) as total_business_units,
    COUNT(location_id) as mapped_to_id,
    COUNT(location_name) as has_name,
    COUNT(CASE WHEN location_id IS NULL THEN 1 END) as missing_id
FROM business_units 
WHERE deleted_at IS NULL;

-- 5.2 Test join przez foreign key
SELECT 
    l.nazwa as lokal,
    COUNT(bu.id) as business_units,
    SUM(bu.room_count) as total_rooms
FROM locations l
JOIN business_units bu ON bu.location_id = l.id
WHERE bu.deleted_at IS NULL AND l.deleted_at IS NULL
GROUP BY l.id, l.nazwa
ORDER BY business_units DESC;

-- 5.3 Sprawdzenie spójności nazw vs ID
SELECT 
    bu.location_name,
    bu.location_id,
    l.nazwa as actual_name,
    CASE 
        WHEN bu.location_name LIKE '%' || l.miasto || '%' 
         AND bu.location_name LIKE '%' || l.ulica || '%' 
        THEN 'MATCH' 
        ELSE 'MISMATCH' 
    END as name_consistency
FROM business_units bu
JOIN locations l ON bu.location_id = l.id
WHERE bu.deleted_at IS NULL;
```

## 🚀 KORZYŚCI FOREIGN KEY UPGRADE

### 1. **WYDAJNOŚĆ**
- ✅ Join przez INT zamiast TEXT LIKE '%...%'
- ✅ Indeksy na foreign key (automatic)
- ✅ Szybsze zapytania o ajentów w lokalu

### 2. **INTEGRALNOŚĆ DANYCH**
- ✅ Constraint zapobiega osieroconym rekordom
- ✅ Cascade delete/update
- ✅ Eliminacja błędów w nazwach

### 3. **CZYTELNOŚĆ KODU**
```sql
-- STARE (prone to errors):
WHERE bu.location_name LIKE '%Szczecin%' AND bu.location_name LIKE '%Mieszka%'

-- NOWE (clean & fast):
WHERE bu.location_id = 90
```

### 4. **PRZYSZŁOŚCIOWOŚĆ**
- ✅ Gotowość na zmiany nazw lokali
- ✅ Łatwiejsze refactoring
- ✅ Standard database design

## 📋 HARMONOGRAM WDROŻENIA

### Faza 1: Przygotowanie (30 min)
1. ✅ Backup baz danych
2. ✅ Mapowanie wszystkich location_id
3. ✅ Weryfikacja spójności

### Faza 2: Upgrade (45 min)
1. ✅ UPDATE wszystkich brakujących location_id
2. ✅ Modernizacja kodu aplikacji  
3. ✅ Testy funkcjonalności

### Faza 3: Optymalizacja (15 min)
1. ✅ Dodanie foreign key constraint (opcjonalne)
2. ✅ Deprecation warning dla location_name
3. ✅ Performance monitoring

## ⚠️ RYZYKO I MITIGATION

### RYZYKO NISKIE
- ✅ `location_id` już istnieje - nie tworzymy nowych kolumn
- ✅ Częściowo używane - testowane w praktyce
- ✅ Backward compatibility - oba sposoby działają równolegle

### ROLLBACK PLAN
```sql
-- W przypadku problemów:
UPDATE business_units 
SET location_id = NULL 
WHERE id IN (SELECT id FROM business_units_backup_fk_upgrade);

-- Przywrócenie starego kodu aplikacji z git
git checkout HEAD~1 blueprints/lokale_clean.py
```

## 🎯 REZULTAT

**PO UPGRADE:**
- ✅ Wszystkie business_units mają `location_id`
- ✅ Szybkie join przez foreign key
- ✅ Integralność danych zagwarantowana
- ✅ Przygotowanie na przyszłe rozszerzenia
- ✅ Zachowana backward compatibility (`location_name` zostaje)

**READY FOR PRODUCTION** 🚀
# 💰 SYSTEM BILANSOWANIA - WYMAGANIA I ROZWIĄZANIA
**Dokument specyfikacji systemu bilansów dla agentów Fakturnik**

## 📅 **OKRESY ROZLICZENIOWE**

### Format Okresów
- **Wzorzec**: `15.MM.YY-14.MM+1.YY` 
- **Przykład**: `15.07.25-14.08.25` (15 lipca - 14 sierpnia)
- **Logika**: Okres rozpoczyna się 15. dnia miesiąca, kończy 14. dnia miesiąca następnego

### Implementacja
```python
# Przykład generowania okresu
def generate_period(year, month):
    start_date = f"15.{month:02d}.{year % 100:02d}"
    next_month = month + 1 if month < 12 else 1
    next_year = year if month < 12 else year + 1
    end_date = f"14.{next_month:02d}.{next_year % 100:02d}"
    return f"{start_date}-{end_date}"
```

## 💸 **PODZIAŁ PRZYCHODÓW**

### Stały Podział Procentowy
- **52% dla agenta** - główny udział w przychodach
- **10% marketing** - koszty promocji i reklamy  
- **38% firma** - marża firmy

### Implementacja
```python
REVENUE_SPLIT = {
    'agent': 0.52,     # 52%
    'marketing': 0.10, # 10% 
    'company': 0.38    # 38%
}

agent_share = total_revenue * REVENUE_SPLIT['agent']
```

## 🏢 **KOSZTY I MULTIPLIERS**

### Kategorie z Multiplikatorami
```python
CATEGORY_MULTIPLIERS = {
    'Czynsz franczyza': 1.15,  # 115% - markup franczyzy
    'Media': 1.0,
    'Wyposażenie': 1.0,
    'Koszty centrala': 1.0,
    'Instrumenty': 1.0,
    'Instrumenty rytmika': 1.0,
    'Akcesoria muzyczne': 1.0,
    'Wynagrodzenia': 1.0,
    'ZUS, PIT': 1.0,
    'Remont': 1.0
}
```

### Proporcjonalny Rozkład Kosztów
- **Baza proporcji**: Liczba sal w każdym business unit
- **Zasada**: Koszty typu "ajent" dzielone proporcjonalnie między business units
- **Wzór**: `koszt_per_unit = total_koszt * (unit_rooms / total_agent_rooms)`

## 🏬 **BUSINESS UNITS**

### Struktura Business Unit
```json
{
  "id": "uuid",
  "csvId": "ArtyzWarszawa",
  "firmName": "Artyz Warszawa Sp. z o.o.",
  "lokalName": "Warszawa Centrum", 
  "roomCount": 5,
  "nip": "1234567890",
  "address": {
    "ulica": "ul. Główna 123",
    "kod_pocztowy": "00-001",
    "miasto": "Warszawa"
  }
}
```

### Rola w Systemie
- **CSV_ID** - identyfikator do mapowania przychodów z CSV
- **roomCount** - baza do proporcjonalnego rozkładu kosztów
- **Business units** przypisane do każdego agenta

## 🔄 **BILLING MODES**

### Mode 1: SEPARATE (Oddzielne rozliczenie)
- **Zasada**: Każdy business unit rozliczany niezależnie
- **Wynik**: Osobny balans dla każdego business unit agenta
- **Zastosowanie**: Agent chce widzieć wyniki per lokalizacja/firma

### Mode 2: COMBINED (Łączne rozliczenie)  
- **Zasada**: Wszystkie business units agenta sumowane
- **Wynik**: Jeden zbiorczy balans dla agenta
- **Zastosowanie**: Agent chce widzieć łączny wynik

### Implementacja Wyboru
```python
# W konfiguracji agenta
agent_config = {
    "billing_mode": "separate",  # lub "combined"
    "business_units": [...],
    "combine_units": False       # True dla combined mode
}
```

## 📊 **DASHBOARD BILANSÓW**

### Struktura Tabeli
```
| Agent | Business Unit | Okres | Przychody | Koszty | Saldo Miesięczne | Saldo Skumulowane | Faktura? |
|-------|---------------|-------|-----------|--------|------------------|-------------------|----------|
| Jan K | Artyz Warszawa| 15.07-14.08 | 15,000 | 8,000 | +7,000 | +12,000 | TAK |
| Jan K | Artyz Kraków  | 15.07-14.08 | 8,000  | 5,000 | +3,000 | +5,500  | TAK |
```

### Funkcjonalności Dashboard
- **Filtrowanie** po agencie, okresie, business unit
- **Sortowanie** po saldzie, dacie, agencie
- **Eksport** do CSV/Excel
- **Generowanie faktur** dla dodatnich sald

## 🧮 **LOGIKA KALKULACJI**

### Proces Kalkulacji
1. **Pobranie przychodów** (52% z total revenue dla agenta/business unit)
2. **Pobranie kosztów** (z tabeli faktury z multiplikatorami)
3. **Saldo miesięczne** = przychody - koszty
4. **Saldo skumulowane** = poprzednie skumulowane + miesięczne
5. **Wymóg faktury** = saldo skumulowane > 0

### Przykład Combined Mode
```python
# Agent ma 2 business units: 5 sal + 3 sale = 8 sal total
# Koszt "ajent" = 1000 PLN
unit1_cost = 1000 * (5/8) = 625 PLN  # Warszawa
unit2_cost = 1000 * (3/8) = 375 PLN  # Kraków  

# W combined mode: suma obu = 1000 PLN total
```

## 📝 **BAZA DANYCH**

### Rozszerzenia Schematów
```sql
-- Revenue entries z business unit
ALTER TABLE revenue_entries ADD COLUMN business_unit_id TEXT;
ALTER TABLE revenue_entries ADD COLUMN csv_id TEXT;

-- Agent balances z billing mode
ALTER TABLE agent_balances ADD COLUMN billing_mode TEXT DEFAULT 'combined';
ALTER TABLE agent_balances ADD COLUMN business_unit_id TEXT;

-- Agent configuration  
CREATE TABLE agent_billing_config (
    agent_id INTEGER,
    billing_mode TEXT DEFAULT 'combined',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## ✅ **PODSUMOWANIE USTALEŃ**

### Potwierdzone Wymagania
- ✅ **Okresy**: 15.MM-14.MM+1 format
- ✅ **Podział**: 52% agent, 10% marketing, 38% firma  
- ✅ **Multipliers**: Czynsz 115%, reszta 100%
- ✅ **Business Units**: Firma/podmiot per agent z CSV_ID
- ✅ **Billing Modes**: Separate vs Combined per agent
- ✅ **Proporcje**: Rozkład kosztów based on roomCount

### Status Implementacji
- 🔧 **W trakcie**: Analiza istniejącego billing_engine.py
- 📋 **Następny krok**: Implementacja business unit integration
- 🎯 **Cel**: Dashboard jak tabela przychodów z balansami

---
**📅 Utworzono**: 2025-08-16  
**👤 Ustalone z**: User w sesji Claude Code  
**🔄 Status**: Wymagania zatwierdzone, gotowe do implementacji
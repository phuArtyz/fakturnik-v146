# 📊 OBECNA LOGIKA BILANSÓW - ANALIZA SYSTEMU

**Data analizy:** 2025-08-01  
**Status:** KRYTYCZNY BŁĄD - bilanse skumulowane zawsze 0.0  
**Cel:** Dokumentacja przed przeprojektowaniem  

---

## 🏗️ ARCHITEKTURA OBECNEGO SYSTEMU

### Główne komponenty:
```
services/
├── monthly_balance_calculator.py    # Core billing engine
├── revenue_service.py              # CSV import & business unit mapping  
├── cost_service.py                 # Google Sheets cost calculation
└── google_sheets_reader.py         # Invoice data from sheets
```

### Przepływ obliczeń:
```
1. CSV REVENUES → revenue_service.py → revenue_entries.json
2. GOOGLE SHEETS COSTS → cost_service.py → proportional allocation  
3. BALANCE = revenues - costs → monthly_balance_calculator.py
4. CUMULATIVE = previous + monthly → ❌ BUG: zawsze 0.0
5. INVOICE if cumulative > 0 → PDF generation
```

---

## 💰 FORMULA KOSZTÓW (DZIAŁA POPRAWNIE)

### Cost Allocation Logic:
```python
# services/cost_service.py:249-274
def _calculate_proportional_cost(self, base_amount: float, multiplier: float, 
                               bu_room_count: float, lokal: str) -> float:
    # Zastosuj mnożnik kategorii
    multiplied_amount = base_amount * multiplier
    
    # Podziel proporcjonalnie na sale
    total_rooms_in_location = self._get_total_rooms_for_location(lokal)
    
    if total_rooms_in_location > 0:
        proportion = bu_room_count / total_rooms_in_location
        proportional_cost = multiplied_amount * proportion
    else:
        proportional_cost = multiplied_amount
    
    return round(proportional_cost, 2)
```

### Kategorie z multiplierami:
```python
# Billable categories (agent pays):
BILLABLE = ["Czynsz franczyza", "Media", "Wyposażenie", "Instrumenty", "Akcesoria muzyczne"]

# Special multipliers:
if category == "Czynsz franczyza":
    multiplier = 1.15  # +15% markup
else:
    multiplier = 1.0   # Standard rate
```

---

## 📈 PRZYCHODY (DZIAŁA POPRAWNIE)

### CSV Import Process:
```python
# services/revenue_service.py:25-132
def parse_csv_revenues(self, csv_file_path: str, period: Optional[str] = None):
    # 1. Parse CSV and group by "ID firmy" 
    # 2. Auto-detect period from dates (15.MM-14.MM+1)
    # 3. Map CSV IDs to business units
    # 4. Return totals per business unit
```

### Revenue Breakdown (52% agent share):
```python  
# services/revenue_service.py:434-448
def calculate_revenue_breakdown(self, total_amount: float) -> Dict[str, float]:
    return {
        'agent_share': round(total_amount * 0.52, 2),      # 52%
        'marketing_share': round(total_amount * 0.10, 2),  # 10%  
        'company_margin': round(total_amount * 0.38, 2)    # 38%
    }
```

### Business Unit Mapping:
```python
# CSV "ID firmy" → business_unit_id → agent_id
# Używa system_memory.get_ajenci() → businessUnits → csvId matching
```

---

## ❌ KRYTYCZNY BŁĄD - BILANS SKUMULOWANY

### Problem lokalizacja:
```python
# services/monthly_balance_calculator.py:307-317
def _get_previous_cumulative_balance(self, bu_id: str, current_period: str) -> float:
    """
    Pobiera poprzednie skumulowane saldo dla business unit
    TODO: Implement proper period logic (previous period calculation)
    """
    try:
        # Na razie zwróć 0 - w przyszłości znajdź poprzedni okres
        return 0.0  # ❌ ZAWSZE ZERO!
    except Exception as e:
        logger.warning(f"⚠️ Błąd pobierania poprzedniego salda dla {bu_id}: {e}")
        return 0.0
```

### Wpływ na logikę biznesową:
```python
# services/monthly_balance_calculator.py:132-137
# 4. POPRZEDNIE SALDO (TODO: implement cumulative logic)
previous_cumulative = self._get_previous_cumulative_balance(bu_id, period)  # ❌ = 0.0
cumulative_balance = round(previous_cumulative + monthly_balance, 2)        # = monthly_balance
```

### Konsekwencje:
- Bilans skumulowany = bilans miesięczny (brak historii)
- Faktury generowane co miesiąc (zamiast tylko gdy skumulowany > 0)
- Brak "noszenia" ujemnych bilansów z miesiąca na miesiąc
- Logika biznesowa całkowicie złamana

---

## 🔄 BILLING MODES (DZIAŁAJĄ)

### Separate Mode (domyślny):
```python
# Każdy business unit = osobna faktura
billing_entry = {
    "billing_id": f"{agent_id}_{period}_{bu_id}",
    "business_unit_id": bu_id,
    "monthly_balance": bu_balance.get('monthly_balance', 0),
    "cumulative_balance": bu_balance.get('cumulative_balance', 0),
    "invoice_required": bu_balance.get('invoice_required', False)
}
```

### Consolidated Mode:
```python
# Wszystkie business units = jedna faktura
consolidated_balance = {
    "billing_id": f"{agent_id}_{period}_consolidated", 
    "business_units": [bu.get('business_unit_id') for bu in bu_balances],
    "total_revenues": sum(bu.get('total_revenues', 0) for bu in bu_balances),
    "total_costs": sum(bu.get('total_costs', 0) for bu in bu_balances)
}
```

---

## 📊 STRUKTURA DANYCH

### monthly_balances.json:
```json
{
  "version": "1.0",
  "last_updated": "2025-07-31T...",
  "balances": [
    {
      "billing_id": "103_15.06.25-14.07.25_42",
      "agent_id": 103,
      "period": "15.06.25-14.07.25",
      "business_unit_id": 42,
      "total_revenues": 15000.00,
      "total_costs": 2600.00,
      "monthly_balance": 12400.00,
      "previous_cumulative": 0.0,        // ❌ ZAWSZE 0.0
      "cumulative_balance": 12400.00,    // = monthly_balance
      "invoice_required": true,          // ❌ ZAWSZE TRUE gdy monthly > 0
      "calculation_date": "2025-07-31T..."
    }
  ]
}
```

### revenue_entries.json:
```json
{
  "version": "1.0", 
  "entries": [
    {
      "id": "uuid-here",
      "period": "15.06.25-14.07.25",
      "csv_company_id": "103",
      "business_unit_id": 42,
      "agent_id": 103,
      "total_amount": 15000.00,
      "invoice_count": 12,
      "category": "Revenue Import",
      "imported_date": "2025-07-31T...",
      "imported_by": "admin"
    }
  ]
}
```

---

## 🎯 ZALETY OBECNEGO SYSTEMU

### ✅ Co działa dobrze:
1. **CSV import** - automatyczne parsowanie, auto-detect period
2. **Business unit mapping** - CSV ID → system_memory lookup  
3. **Cost calculation** - proporcjonalne dzielenie, multipliers
4. **Google Sheets integration** - real-time cost data
5. **Billing modes** - separate/consolidated per agent
6. **Period handling** - 15.MM-14.MM+1 format
7. **Data persistence** - JSON file storage
8. **Revenue breakdown** - 52/10/38% split calculation

### 📊 Metryki działające:
- **Przychody** - dokładne, z breakdown per kategoria
- **Koszty** - proporcjonalne allocation z multiplierami  
- **Bilans miesięczny** - revenues - costs
- **Invoice generation** - PDF creation logic ready

---

## ❌ PROBLEMY DO NAPRAWY

### 🚨 Krytyczne:
1. **Bilans skumulowany zawsze 0.0**
   - Brak implementacji `_get_previous_cumulative_balance()`
   - Brak logiki previous period calculation
   - Faktury generowane co miesiąc zamiast when cumulative > 0

### ⚠️ Średnie:
2. **Za dużo komplikacji** 
   - 4 serwisy dla prostego: revenues - costs = balance
   - Business unit level vs agent level confusion
   - Billing modes add complexity without clear benefit

3. **Period logic** 
   - Brak proper previous period detection
   - Manual period input vs auto-detection conflicts
   - No validation czy period już calculated

4. **Error handling**
   - Google Sheets failures = zero costs (może być OK jako fallback)
   - Missing CSV mappings = skip silently
   - No validation czy wszystkie business units have data

---

## 🔧 PROPOZYCJE UPROSZCZEŃ

### Zamiast 4 serwisów:
```
CURRENT: CSV → revenue_service → cost_service → monthly_calculator → billing_engine
PROPOSED: CSV + Sheets → simple_billing_service → balances.json
```

### Zamiast business unit level:
```
CURRENT: Per business unit calculations → aggregate to agent
PROPOSED: Agent level calculations (sum revenues, sum costs per agent)
```

### Zamiast complex cumulative:
```
CURRENT: Load previous from JSON → calculate cumulative → save  
PROPOSED: Simple running total in database with proper previous period lookup
```

---

## 🎯 DOCELOWA LOGIKA (do omówienia)

### Proste kroki:
1. **Import CSV** → group by agent_id → total revenues per agent
2. **Query Sheets** → calculate costs per agent (proportional by rooms)  
3. **Calculate balance** → revenues - costs per agent
4. **Load previous cumulative** → from saved balances (fixed logic)
5. **New cumulative** → previous + monthly
6. **Generate invoice** → if cumulative > 0, reset cumulative to 0
7. **Save to JSON** → monthly + cumulative balances

### Pytania do usera:
1. Czy chcemy business unit level czy agent level billing?
2. Czy billing modes (separate/consolidated) są potrzebne?
3. Jak dokładnie ma działać cumulative balance z poprzednich miesięcy?
4. Czy Google Sheets failure = zero costs czy error?

---

**NEXT STEP:** Deploy current code to production (bez danych), potem redesign billing logic
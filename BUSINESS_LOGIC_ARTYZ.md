# ARTYZ - BUSINESS LOGIC & BILLING SYSTEM SPECIFICATION

## 🏢 BUSINESS MODEL OVERVIEW

### Company Structure
- **Artyz** = Firma franczyzowa działająca w systemie ajenckim
- **Agent** = Osoba fizyczna zakładająca działalność i prowadząca szkołę Artyz w lokalu
- **Podmiot/Firma** = Jednostka biznesowa ajenta (może ich mieć kilka)
- **Lokal** = Fizyczne miejsce prowadzenia działalności
- **Sale** = Pomieszczenia w lokalu używane przez firmy

### Kluczowa Logika Biznesowa

#### Hierarchy: Agent → Firmy → Lokale → Sale
```
Agent (osoba fizyczna)
├── Firma A (ID z Artyx4.0)
│   ├── Lokal 1 - używa 2/4 sal (50% kosztów)
│   └── Przychody z subskrypcji
├── Firma B (ID z Artyx4.0)  
│   ├── Lokal 1 - używa 2/4 sal (50% kosztów)
│   └── Przychody z subskrypcji
└── BILANS = Firma A + Firma B
```

#### Przychody (Revenue)
- **Źródło**: System Artyx4.0 (przyszłe API)
- **Jednostka**: ID podmiotu (firma ajenta)
- **Import**: CSV z przychodami per ID
- **Przydzielenie**: ID podmiotu → Agent w Fakturnik
- **Bilansowanie**: Rozdzielnie (Firma A + Firma B) lub łącznie (suma)

#### Koszty (Costs)  
- **Przypisanie**: Do lokalu (nie bezpośrednio do firmy)
- **Dystrybucja**: Proporcjonalnie według użycia sal
- **Przykład**: Lokal 4 sale, Firma używa 4 sale = 100% kosztów
- **Kategorie**: Nie wszystkie kategorie kosztowe są bilansowane
- **Typy bilansowania**: 
  - `Ajent` (9 kategorii) - **TYLKO TE** liczą się do bilansu ajenta
  - `Remont` (5 kategorii) - koszty remontów, **NIE BILANSOWANE**  
  - `Brak` (1 kategoria) - inne, **NIE BILANSOWANE**
- **Kategorie bilansowane** (billing_type = 'Ajent'):
  - `Czynsz franczyza`: 1.15 (115% - jedyna z narzutem)
  - `Media, Bilansowe, Koszty centrala`: 1.0 (100%)
  - `Wynagrodzenia, ZUS, PIT`: 1.0 (100%)  
  - `Prowizje, Transport`: 1.0 (100%)
- **Kalkulacja**: (koszt_faktury × mnożnik) × % użycia sal

#### Preferencje Bilansowania
- **Rozdzielnie**: Agent chce widzieć Firma A osobno, Firma B osobno
- **Łącznie**: Agent chce widzieć tylko sumę wszystkich firm
- **Elastyczność**: Możliwość zmiany preferencji

#### Rozliczenia Bilansowe
- **Kumulacja**: Salda ZAWSZE się sumują (dodatnie + ujemne)
- **Saldo dodatnie**: Ajent może wystawić fakturę (po skonsumowaniu długu)
- **Saldo ujemne**: Dług do Artyz, przepisywany na kolejny miesiąc
- **Logika**: current_cumulative = previous_cumulative + monthly_balance
- **Faktura**: Tylko gdy current_cumulative > 0 (po pokryciu całego długu)

## 🗄️ DATABASE SCHEMA REQUIREMENTS

### Business Entities (Podmioty/Firmy)
```sql
- external_id (z Artyx4.0 API)
- name, nip
- agent_id (link do ajenta)
- billing_preference (separate/combined)
```

### Enhanced Locations (Lokale)
```sql  
- name, address, city
- total_rooms (ilość sal)
- monthly_costs (czynsz, media, inne)
```

### Firm-Location Assignments
```sql
- business_entity_id → location_id  
- rooms_used (ile sal używa firma)
- assignment_percentage (auto-calc)
```

### Cost Allocations (Alokacja Kosztów)
```sql
- invoice_id → business_entity_id
- allocated_amount (kwota przypisana)
- allocation_percentage (% kosztów lokalu)
```

### Agent Billing Summary
```sql
- agent_id, period_code
- total_revenue, total_costs, monthly_balance
- previous_cumulative, current_cumulative
- billing_preference, firm_count
- invoice_required (boolean - czy dodatni bilans)
- invoice_generated (boolean - czy faktura wystawiona)
- calculation_details (JSON breakdown)
```

## ⚙️ BUSINESS PROCESSES

### Process 1: Dodawanie Nowego Ajenta
1. **Dodaj Ajenta** (osoba fizyczna)
2. **Dodaj Podmioty** (firmy z ID z Artyx4.0)
3. **Przypisz Lokale** (z listy dostępnych)
4. **Ustaw Sale** (ile sal każda firma używa)
5. **Ustaw Preferencje** (rozdzielnie/łącznie)

### Process 2: Import Przychodów
1. **CSV z Artyx4.0** (ID podmiotu → przychód)
2. **Walidacja ID** (czy wszystkie ID są w systemie)
3. **Mapowanie** (ID → business entity)
4. **Import** do tabeli revenue_entries

### Process 3: Kalkulacja Kosztów  
1. **Import Faktury** (kategoria + lokal)
2. **Filtrowanie** (tylko kategorie billing_type = 'Ajent')
3. **Mnożnik** (kwota × category.multiplier)
4. **Identyfikacja Lokalu** (które firmy w tym lokalu)
5. **Kalkulacja %** (na podstawie użycia sal)
6. **Alokacja** ((koszt × mnożnik) × % sal → firma)

### Process 4: Generowanie Bilansu
1. **Per Firma**: Przychody - Alokowane koszty
2. **Per Agent**: Suma/rozdzielenie według preferencji
3. **Kumulacja**: current_cumulative = previous_cumulative + monthly_balance
4. **Rozliczenie**: 
   - Jeśli current_cumulative > 0 → Ajent może wystawić fakturę (po skonsumowaniu długu)
   - Jeśli current_cumulative ≤ 0 → Dług przenoszony na kolejny miesiąc
5. **Raport**: Breakdown per firma (jeśli rozdzielnie)

## 🎯 UI/UX REQUIREMENTS

### Admin Dashboard (Widok Zbiorczy)
- **Tabela Bilansów** (jak Excel - wszystkie ajenci)
- **KPI Cards** (suma przychodów, kosztów, bilanse)
- **Filtry** (okres, miasto, status bilansu)
- **Export** (CSV, Excel dla księgowości)

### Agent Management (Zarządzanie Ajentami)
- **Lista Ajentów** + business entities
- **Dodawanie Podmiotu** (external_id, nazwa, NIP)
- **Przypisywanie Lokali** (drag & drop?)
- **Ustawianie Sal** (visual selector)

### Location Management (Zarządzanie Lokalami) 
- **Lista Lokali** + koszty miesięczne
- **Przypisanie Firm** (które firmy w lokalu)
- **Wizualizacja Sal** (wykorzystanie room usage)
- **Historia Kosztów** (czynsz, media, inne)

### Revenue Import (Import Przychodów)
- **CSV Upload** (walidacja format)
- **ID Mapping** (external_id → business entity)
- **Preview & Validation** przed importem
- **Import Status** (success/failed records)

### Cost Allocation (Alokacja Kosztów)
- **Pending Allocations** (faktury do przypisania)
- **Allocation Rules** (auto/manual override)
- **Audit Trail** (historia alokacji)
- **Adjustment Tools** (ręczne korekty)

### Billing Dashboard (Dashboard Bilansów)
- **Per Agent View** (z breakdown per firma)
- **Combined vs Separated** (toggle view)
- **Period Navigation** (miesiące/kwartały)
- **Drill-down** (agent → firmy → koszty/przychody)

## 🎨 UI DESIGN PRINCIPLES

### Consistent with Current System
- **Colors**: #AFD117 (green), #143134 (dark), #F8F9FA (light)
- **Font**: TransformaSans variable
- **Layout**: Similar to existing tabela kosztowa
- **Components**: Cards, modals, sidebars jak obecne

### User Experience Focus
- **Intuitive Flow**: Agent → Firmy → Lokale → Sale
- **Visual Feedback**: Loading states, validation errors
- **Bulk Operations**: Multi-select, batch actions  
- **Mobile Responsive**: Tables adapt to smaller screens

## 🔧 TECHNICAL REQUIREMENTS

### Data Migration Strategy
1. **Phase 1**: Extend current schema (business_entities)
2. **Phase 2**: Migrate existing agents to new structure
3. **Phase 3**: Build cost allocation engine
4. **Phase 4**: Enhance billing calculations
5. **Phase 5**: New UI components

### Integration Points
- **Artyx4.0 API**: External ID synchronization
- **Current System**: Leverage existing invoice import
- **Google Sheets**: Enhanced for new data structure
- **Reporting**: Export formats compatible with accounting

### Performance Considerations
- **Indexed Queries**: Fast lookups for large datasets
- **Caching Layer**: Expensive calculations cached
- **Pagination**: Large tables with proper pagination
- **Background Jobs**: Heavy calculations run async

## 🚀 IMPLEMENTATION ROADMAP

### Immediate Next Steps (Today)
1. **Create new tables** (business_entities, locations enhanced)  
2. **Build basic UI** (agent management with entities)
3. **Import sample data** (test with few agents)
4. **Basic cost allocation** (manual assignment)

### Week 1 Goals
- Complete database schema
- Basic agent → business entity management
- Simple cost allocation (equal split)
- Revenue import (CSV with mapping)

### Week 2-3 Goals
- Advanced cost allocation (room-based)
- Billing preference handling
- Admin dashboard with collective view
- Agent individual billing view

### Month 1 Goals
- Full system integration
- Artyx4.0 API integration
- Complete UI/UX polish
- User acceptance testing

## 📋 BUSINESS SCENARIOS TO TEST

### Test Case 1: Single Agent, Single Firm
- Agent A → Firma X → Lokal 1 (4/4 sale) → 100% kosztów

### Test Case 2: Single Agent, Multiple Firms  
- Agent B → Firma Y (2/4 sale), Firma Z (2/4 sale) → 50%/50% kosztów

### Test Case 3: Multiple Agents, Shared Location
- Agent C + Agent D → Lokal 2 → proporcjonalne koszty

### Test Case 4: Agent Preference Changes
- Agent E: combined → separated (historical data)

### Test Case 5: Mid-Period Location Change
- Firma przeprowadza się w środku miesiąca → pro-rata

### Test Case 6: Bilans Kumulacyjny
- **Miesiąc 1**: Przychód 1000, Koszt 1500 = -500 (przeniesienie)
- **Miesiąc 2**: Przychód 1200, Koszt 800 = +400, Saldo -100 (przeniesienie)  
- **Miesiąc 3**: Przychód 1100, Koszt 900 = +200, Saldo +100 (faktura!)

### Test Case 7: Multiple Firms Cumulative Balance
- Ajent ma Firma A (+300) i Firma B (-200) = Łącznie +100 (faktura)

### Test Case 8: Cost Allocation with Multipliers
- **Faktura**: Czynsz franczyza 1000 zł (mnożnik 1.15)
- **Koszt do alokacji**: 1000 × 1.15 = 1150 zł
- **Lokal**: 4 sale, Firma A używa 2 sale (50%)
- **Alokacja**: 1150 × 50% = 575 zł dla Firma A

### Test Case 9: Non-Billable Categories
- **Faktura**: Remont 2000 zł (billing_type = 'Remont')
- **Rezultat**: **NIE ALOKOWANE** do ajenta (pominięte w bilansie)
- **Uwaga**: Tylko kategorie 'Ajent' liczą się do bilansu

---

*Last updated: 2025-08-15*  
*Author: Claude Code based on business requirements from Artyz team*
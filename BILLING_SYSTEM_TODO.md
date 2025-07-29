# BILLING SYSTEM - TODO & REQUIREMENTS

## 📋 CORE REQUIREMENTS

### BUSINESS MODEL
- **1 Business Unit = 1 potencjalna faktura**
- **Agent może mieć billing_mode**: `"separate"` | `"consolidated"`
- **separate**: każdy business unit = osobna faktura, ajent ustala proporcje
- **consolidated**: wszystkie business units = jedna wspólna faktura

### KALENDARZ ROZLICZENIOWY
- **Okres**: 15.MM - 14.MM+1 
- **Generowanie**: 20. dnia miesiąca (za pełny poprzedni okres)
- **Przypomnienia**:
  - 16.MM: "Upload przychodów" 
  - 18.MM: "Sprawdź faktury kosztowe"
  - 20.MM: "Bilanse wygenerowane"

### NOTIFICATION SYSTEM
- **Role-based recipients**: Admin/Księgowa/Manager (checkboxy w settings)
- **Email templates**: Upload reminder, Invoice check, Billing generated
- **Agent emails**: Podsumowanie + faktura PDF (jeśli bilans > 0)

---

## 🚧 IMPLEMENTATION PHASES

### ✅ COMPLETED
- [x] Cost Service z Google Sheets Reader
- [x] Category system z billingType + multipliers  
- [x] Agent management z business units
- [x] Revenue import system

### 🔄 PHASE 1: Monthly Balance Calculator (CURRENT)
- [ ] **MonthlyBalanceCalculator class**
  - [ ] Integracja przychodów (revenue_entries.json) + kosztów (Cost Service)
  - [ ] Logika skumulowanego salda (previous + monthly = cumulative)  
  - [ ] Zapis do monthly_balances.json
  - [ ] Obsługa billing_mode (separate vs consolidated)

### 📊 PHASE 2: Admin Dashboard  
- [ ] **Billing Overview Page** `/bilanse/admin`
  - [ ] Tabela wszystkich ajentów z bilansami za okres
  - [ ] Drill-down do szczegółów ajenta
  - [ ] Status indicator (uploaded revenues, complete invoices)
  - [ ] Manual "Przelicz ponownie" button
- [ ] **Agent Details View**
  - [ ] Pełna tabela jak u Aleksandry (przychody/koszty/bilans)
  - [ ] Historia poprzednich okresów
  - [ ] Override/korekta bilansów

### 🧑‍💼 PHASE 3: Agent Management Extensions
- [ ] **Billing Mode Configuration**
  - [ ] Nowe pole `billing_mode` w agent data
  - [ ] UI w panelu ajentów: radio buttons (separate/consolidated)
  - [ ] Transfer business units między ajentami (Sikora→Łozińska)
- [ ] **Business Unit Management** 
  - [ ] Deaktywacja ajentów (zachowanie business units)
  - [ ] Przenoszenie CSV ID między ajentami

### 🔐 PHASE 4: Agent Authentication & Dashboard
- [ ] **Agent Login System**
  - [ ] Rozszerzenie auth_manager o role "agent"
  - [ ] Agent może widzieć tylko swoje dane
- [ ] **Agent Dashboard** `/agent/dashboard`
  - [ ] Moje firmy (business units)
  - [ ] Tabela bilansowa (jak Aleksandra)
  - [ ] Historia okresów
  - [ ] Download faktur PDF
  - [ ] Profil/edycja danych firm (NIP, etc.)

### 📄 PHASE 5: Invoice Generation  
- [ ] **PDF Generator**
  - [ ] Template faktury prowizyjnej  
  - [ ] Osobne faktury (separate mode) vs jedna faktura (consolidated)
  - [ ] Auto-dodanie faktury ajenta jako koszt do następnego okresu
- [ ] **Email System**
  - [ ] Wysyłka do ajentów z podsumowaniem + PDF
  - [ ] Templaty emaili (różne dla separate/consolidated)

### 🤖 PHASE 6: Automation & Scheduling
- [ ] **Billing Scheduler** 
  - [ ] Cron job na 16., 18., 20. dzień miesiąca
  - [ ] Auto-generowanie bilansów
  - [ ] Email notifications (role-based recipients)
- [ ] **Dashboard Alerts**
  - [ ] Status check: revenues uploaded, invoices complete
  - [ ] Countdown do generowania bilansów

### 📱 PHASE 7: Mobile Upload System (KILLER FEATURE!)
- [ ] **Telegram Bot Integration**
  - [ ] Bot do wysyłania zdjęć paragonów z telefonu
  - [ ] Automatyczne OCR i import do systemu  
  - [ ] Potwierdzenia i notyfikacje "✅ Paragon zaimportowany"
  - [ ] Commands: `/upload`, `/status`, `/help`
- [ ] **Alternative: Mobile Web Upload**
  - [ ] PWA z Camera API (`input capture="camera"`)
  - [ ] Bezpośredni upload z aparatu telefonu
  - [ ] Offline support dla później sync
- [ ] **Email Gateway** (backup option)
  - [ ] Dedicated email (paragon@firma.com)
  - [ ] Auto-processing załączników ze zdjęciami
  - [ ] Reply z potwierdzeniem importu

---

## 🎯 CURRENT FOCUS: Monthly Balance Calculator

### MonthlyBalanceCalculator.py - Key Methods:
```python
def calculate_agent_balance(agent_id, period):
    """Główna funkcja - przychody + koszty = bilans"""

def get_business_unit_revenues(bu_id, period): 
    """Przychody z revenue_entries.json per business unit"""

def get_business_unit_costs(bu_id, period):
    """Koszty z Cost Service per business unit"""  

def apply_billing_mode(agent, balances):
    """separate: lista balansów, consolidated: jeden zsumowany"""

def calculate_cumulative_balance(agent_id, period):
    """Previous + Monthly = Cumulative (carry forward)"""

def should_generate_invoice(balance):
    """True jeśli balance > 0"""
```

### Integration Points:
- **Revenue Service**: Existing `/services/revenue_service.py`
- **Cost Service**: New `/services/cost_service.py` ✅  
- **System Memory**: Agent data + business units ✅
- **Data Files**: `revenue_entries.json`, `monthly_balances.json`

---

## 💡 EDGE CASES TO HANDLE

### Agent Scenarios:
1. **Opiela**: 2 firmy, consolidated billing (1 faktura)
2. **Łozińska**: przejmuje od Sikory, separate billing (2 faktury) 
3. **Nowy ajent**: 3 lokale, 2+1 billing (mixed mode - do przemyślenia w przyszłości)

### Data Scenarios:
- Transfer business unit między ajentami
- Deaktywacja ajenta (business units remain)
- Brakujące przychody/koszty dla okresu
- Ujemny bilans (brak faktury)
- Manual override bilansów

### Technical Scenarios:  
- OCR errors w fakturach kosztowych
- Późne dodanie faktur po generowaniu bilansów
- Zmiana kategorii (billing type) w trakcie okresu
- Backup/restore bilansów

---

## 📧 EMAIL TEMPLATES OUTLINE

### 1. Upload Reminder (16.MM)
```
Temat: 🔔 Upload przychodów za okres 15.05-14.06
Do: [role-based recipients]
Treść: Link /przychody/import + deadline 20.MM
```

### 2. Invoice Check (18.MM)  
```
Temat: ⚠️ Sprawdź faktury kosztowe - bilanse za 2 dni
Do: [role-based recipients] 
Treść: Reminder + link do review
```

### 3. Agent Invoice (20.MM)
```
Temat: 📄 Twoja faktura prowizji za 15.06-14.07
Do: agent@email.com
Treść: Podsumowanie + PDF attachment
```

---

## 🔄 NEXT STEPS

1. **Implement MonthlyBalanceCalculator** (integrate revenues + costs)
2. **Create `/bilanse/admin` dashboard** (table view)  
3. **Add billing_mode to agent management**
4. **Test with real data** (Aleksandra, Opiela examples)
5. **Build agent authentication**
6. **PDF generation**
7. **Email automation**
8. **🚀 FUTURE: Mobile Upload System** (Telegram Bot + PWA)

---

*Last updated: 2025-07-28*
*Status: Phase 1 - Monthly Balance Calculator*
*New: 📱 Mobile Upload System added to roadmap (Phase 7)*
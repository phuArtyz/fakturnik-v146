# 📋 TODO LIST - Next Terminal Session
**Wszystkie zadania do wykonania w kolejnej sesji Claude Code**

## 🚨 **CRITICAL BUGS - PRIORYTET 1**

### 🐛 **BUG: Processing → Processed Migration**
- **Issue:** Przetworzona faktura dodana do tabeli poprawnie nie przeszła z processing do processed folder
- **Impact:** Faktury pozostają w processing mimo przetworzenia
- **Files to check:** 
  - `services/dropzone_manager_v2.py`
  - `blueprints/editor.py` (save workflow)
  - Google Drive folder management logic
- **Action:** Debug and fix file movement workflow

### 🐛 **BUG: Google Sheets - Brak daty dodania**
- **Issue:** Przy wrzucaniu faktury do Google Sheets nie pojawia się data dodania
- **Impact:** Brak informacji kiedy faktura została dodana do systemu
- **Files to check:**
  - `services/google_sheets.py` lub podobny
  - Save workflow - kolumna "data_dodania" lub podobna
- **Action:** Debug Google Sheets integration, dodać datę dodania

### ✅ **FIXED: Tabela kosztowa - Weryfikacja działa po deployment** 
- **Issue:** W tabeli kosztowej nie można było kliknąć weryfikacji 
- **Status:** ✅ FIXED - User potwierdził że weryfikacja działa po v1.45.22 deployment
- **Root cause:** Prawdopodobnie problem z poprzednią wersją JavaScript lub cachowaniem
- **Resolution:** Deployment v1.45.22 naprawił problem automatycznie

## 🚀 **UX IMPROVEMENTS - PRIORYTET 2**

### 💡 **Corner Modal UX Feature**  
- **Concept:** Po sprawdzeniu duplikatów/proforma/zaliczek - modal robi się mały i przesuwa w narożnik
- **Benefit:** User może przetwarzać kolejną fakturę podczas progress w tle
- **Question:** Czy proces obciąża system czy lepiej zaczekać?
- **Decision needed:** Feature na teraz czy na później (user chce zacząć bilanse)
- **Files:** `static/js/elegant-save-modal.js`, `static/js/enhanced-save-integration.js`

## 💰 **BILLING SYSTEM - MAIN FOCUS**

### 📊 **Phase 3: Revenue Attribution System** 
- **Goal:** Artyx4.0 mapping integration
- **Status:** Ready to start
- **Priority:** HIGH (user wants to start today)

### 🧮 **Phase 4: Enhanced Billing Calculations**
- **Goal:** Cumulative logic implementation  
- **Status:** Pending Phase 3 completion
- **Priority:** HIGH

### ✅ **Phase 5: Complete UI Redesign - COMPLETED**
- **Goal:** Agent + admin dashboards redesign
- **Status:** ✅ COMPLETED - User confirmed it's done
- **Priority:** ✅ FINISHED

## 🔄 **WORKFLOW IMPROVEMENTS**

### ⚠️ **Duplicate Detection Modal**
- **Issue:** User confirmed it's missing from flow
- **Action:** Restore duplicate detection modal workflow
- **Files:** Modal integration with duplicate API

### 💸 **Advance Payment Modal UI**
- **Goal:** User verification modal (elegant like dropzone)
- **Style:** Match dropzone modal aesthetic
- **Status:** UI design needed
- **Files:** New modal component needed

## 🚀 **DEPLOYMENT TASKS**

### 📦 **Deploy with New Database**
- **Status:** Complete system with real data ready
- **Action:** Deploy to production (remember user's note about deployment)
- **Critical:** Exclude cost database table (as per user instructions)

## 📝 **DOCUMENTATION COMPLETED**
- ✅ **UI Table Styling Guide** - `UI_TABLE_STYLING_GUIDE.md`
- ✅ **Fetch Error Fix** - Enhanced save integration context binding
- ✅ **Baza AI Styling** - Complete styling overhaul documented
- ✅ **Production Server** - 502 error resolution

## 🔧 **TECHNICAL NOTES**

### 🛠️ **Recent Fixes Applied (v1.45.22)**
1. **JavaScript Fetch Context:** Fixed with `.call(window)` binding
2. **Baza AI Styling:** TransformaSans black text, removed striped rows
3. **Production Server:** Restarted successfully, HTTP 302 working

### 📋 **Files Modified in Last Session**
- `static/js/enhanced-save-integration.js` - Fetch context binding
- `templates/ai/dashboard_new_ui.html` - Baza AI styling fixes
- `CLAUDE.md` - Version history updated

### 🎯 **Key Insights for Next Session**
- User prioritizes bilances (billing system) today
- Corner modal is "nice to have" but not blocking  
- Processing folder bug needs debugging
- Remember to commit and deploy after changes

## ⚡ **IMMEDIATE ACTIONS FOR NEXT SESSION**
1. **Debug processing → processed bug** (investigate file movement)
2. **Start billing Phase 3** (revenue attribution - main priority)
3. **Consider corner modal** (quick UX improvement if time allows)
4. **Plan deployment** (remember user needs deploy after fixes)

---
**📅 Created:** 2025-08-15  
**🔄 Session:** v1.45.22 → v1.45.23  
**👤 User Context:** Starting bilances today, corner modal optional  
**🚨 Critical:** Processing folder bug + billing system priority
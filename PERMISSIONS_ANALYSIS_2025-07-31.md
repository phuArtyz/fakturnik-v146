# 🔐 ANALIZA SYSTEMU UPRAWNIEŃ - FAKTURNIK V1.35

## 📋 OBECNY SYSTEM UPRAWNIEŃ

### 🔍 STRUKTURA UPRAWNIEŃ
```python
# auth/auth_manager.py - linia 131-148
permissions = {
    'admin': [
        'view_all_invoices', 'add_invoices', 'edit_invoices', 
        'delete_invoices', 'manage_users', 'view_settings', 
        'export_data', 'manage_settings'
    ],
    'centrala': [
        'view_all_invoices', 'add_invoices', 'edit_invoices',
        'export_data'
    ],
    'agent': [
        'view_own_invoices', 'add_invoices'
    ],
    'user': [
        'view_all_invoices', 'add_invoices'
    ]
}
```

### 🚨 IDENTYFIKOWANE PROBLEMY

#### 1. **NIEDOPASOWANE UPRAWNIENIA DO FUNKCJONALNOŚCI**
- **Brak uprawnień**: `view_bilanse`, `manage_bilanse`, `view_own_bilanse`
- **Nieużywane uprawnienia**: `view_own_invoices` - nie ma implementacji
- **Agent vs User**: Agent ma mniej uprawnień niż zwykły User!

#### 2. **BRAK ROLE-BASED ACCESS CONTROL**
```python
# Przykłady z kodu:
# admin_bilanse.py - linia 22: role in ['admin', 'centrala'] 
# manage.py - linia 366: role in ['admin'] 
# Uprawnienia sprawdzane przez ROLE nie przez PERMISSIONS!
```

#### 3. **AGENT BILLING ACCESS - BRAK IMPLEMENTACJI**
- Ajenci nie mają dostępu do swoich rozliczeń
- Brak `agent_id` mapping w user systemie
- Brak filttrowania rozliczeń per agent

## 🎯 PROPONOWANE ROZWIĄZANIE

### 1. **ROZSZERZONY SYSTEM UPRAWNIEŃ INDYWIDUALNYCH**

```python
# Nowe uprawnienia do dodania:
BILLING_PERMISSIONS = [
    'view_all_bilanse',      # Admin/Centrala - wszystkie rozliczenia  
    'view_own_bilanse',      # Agent - tylko swoje rozliczenia
    'manage_bilanse',        # Admin - edycja rozliczeń
    'export_bilanse',        # Export danych billing
    'view_statistics',       # Statystyki systemu
    'manage_agents',         # Zarządzanie ajentami
    'view_cost_breakdown',   # Szczegóły kosztów
]

# Rozszerzone role:
ENHANCED_PERMISSIONS = {
    'admin': [
        # Wszystkie obecne +
        'view_all_bilanse', 'manage_bilanse', 'export_bilanse',
        'view_statistics', 'manage_agents', 'view_cost_breakdown'
    ],
    'centrala': [
        # Obecne +  
        'view_all_bilanse', 'export_bilanse', 'view_statistics',
        'view_cost_breakdown'
    ],
    'agent': [
        'view_own_invoices', 'add_invoices',
        'view_own_bilanse',  # 🆕 KLUCZOWE dla ajentów
    ],
    'user': [
        'view_all_invoices', 'add_invoices'
        # Bez dostępu do rozliczeń
    ]
}
```

### 2. **AGENT-USER MAPPING**

```python
# Rozszerzenie User model:
user = {
    'username': 'adam_peczynski',
    'role': 'agent',
    'agent_id': 101,  # 🆕 Mapowanie do ajenta w system_memory
    'permissions': ['view_own_invoices', 'view_own_bilanse'],
    'custom_permissions': []  # 🆕 Indywidualne uprawnienia
}
```

### 3. **INDYWIDUALNE UPRAWNIENIA - IMPLEMENTACJA**

#### UI Enhancement:
```html
<!-- templates/manage_user_form.html - rozszerzenie -->
<div class="permissions-section">
    <h4>🔐 Uprawnienia indywidualne</h4>
    
    <!-- Podstawowe uprawnienia z roli -->
    <div class="role-permissions">
        <h5>Uprawnienia z roli: {{ user.role }}</h5>
        <!-- Lista read-only z roli -->
    </div>
    
    <!-- Dodatkowe uprawnienia -->
    <div class="custom-permissions">
        <h5>Dodatkowe uprawnienia</h5>
        {% for perm in all_available_permissions %}
        <label>
            <input type="checkbox" name="custom_permissions" 
                   value="{{ perm }}" 
                   {{ 'checked' if perm in user.custom_permissions }}>
            {{ perm }} - {{ permission_descriptions[perm] }}
        </label>
        {% endfor %}
    </div>
</div>
```

#### Backend Enhancement:
```python
# auth/auth_manager.py - rozszerzenie

def get_user_all_permissions(self, username):
    """Zwraca wszystkie uprawnienia użytkownika (role + custom)"""
    user = self.get_user(username)
    if not user:
        return []
    
    role_permissions = self._get_default_permissions(user['role'])
    custom_permissions = user.get('custom_permissions', [])
    
    return list(set(role_permissions + custom_permissions))

def add_custom_permission(self, username, permission):
    """Dodaje indywidualne uprawnienie"""
    # Implementation...

def has_permission(self, username, permission):
    """Sprawdza czy user ma uprawnienie (role + custom)"""
    all_perms = self.get_user_all_permissions(username)
    return permission in all_perms
```

## 🚨 PROBLEM Z ROZLICZENIAMI - ANALIZA

### 🔍 OBECNY STAN
```bash
# Test wykazał:
✅ Ajenci załadowani: 19
✅ Business Units: OK  
✅ Bilans obliczony: dict
📊 Total balance: 0.0  # ⚠️ ZERO - brak danych!
```

### 🔧 PRZYCZYNY ZEROWYCH BILANSÓW

#### 1. **REVENUE SERVICE - BRAK DANYCH**
```python
# services/monthly_balance_calculator.py:169
def _get_business_unit_revenues(self, csv_id: str, period: str):
    revenues = self.revenue_service.get_revenues_for_csv_id(csv_id, period)
    # Prawdopodobnie zwraca 0 - brak danych przychodów
```

#### 2. **COST SERVICE - GOOGLE SHEETS DEPENDENCY**  
```python
# Linia 183: _get_business_unit_costs
# Używa cost_service -> Google Sheets
# Może brakować danych kosztów dla okresu testowego
```

#### 3. **PERIOD MISMATCH**
```python
# Test używa: "15.07.25-14.08.25" 
# Może nie ma danych dla tego okresu w systemie
```

### 🎯 PLAN NAPRAWY ROZLICZEŃ

#### 1. **WERYFIKACJA DANYCH ŹRÓDŁOWYCH**
```bash
# Sprawdź:
1. revenue_entries.json - czy ma dane dla ajentów
2. Google Sheets connection - czy pobiera koszty  
3. Period coverage - czy dane pokrywają okres testowy
```

#### 2. **TESTOWE DANE**
```python
# Stwórz minimalne dane testowe:
revenue_entries = {
    "101": {  # Agent ID
        "15.07.25-14.08.25": {
            "total_revenue": 50000,
            "business_units": {...}
        }
    }
}
```

#### 3. **DEBUG CALCULATORA**
```python
# Dodaj szczegółowe logi do monthly_balance_calculator:
logger.info(f"📊 Revenues: {revenues}")  
logger.info(f"💰 Costs: {costs}")
logger.info(f"🧮 Balance: revenue - costs = {balance}")
```

## 📅 HARMONOGRAM IMPLEMENTACJI (do 14.08)

### 🔥 PRIORYTET 1 (1-2 dni):
1. **Napraw rozliczenia** - debug i fix zerowych bilansów
2. **Agent permissions** - dodaj `view_own_bilanse` i agent_id mapping
3. **Test end-to-end** - pełny test rozliczeń z prawdziwymi danymi

### 📊 PRIORYTET 2 (3-5 dni):
4. **Indywidualne uprawnienia** - UI i backend dla custom permissions  
5. **Agent login** - stwórz konta dla ajentów
6. **Permission decorators** - zastąp role-based przez permission-based

### 🎨 PRIORYTET 3 (po 14.08):
7. **Advanced statistics** - dashboardy per agent
8. **Email reminders** - automatyczne powiadomienia
9. **Room management** - import sal z CSV

## 💡 REKOMENDACJE TECHNICZNE

### 1. **PERMISSIONS FIRST APPROACH**
```python
# Zmień z:
if g.user.get('role') not in ['admin', 'centrala']:

# Na:  
if not has_permission(g.user.get('username'), 'view_all_bilanse'):
```

### 2. **AGENT-CENTRIC DESIGN**
- Każdy ajent = user account z `agent_id`
- Filtrowanie danych po `agent_id` na poziomie API
- Dashboard per agent z własnymi metrykami

### 3. **PROGRESSIVE ENHANCEMENT**
- Start: Fix obecnego systemu (role-based)
- Phase 2: Dodaj custom permissions  
- Phase 3: Full permission-based system

---
**Status**: 🚨 WYMAGANA INTERWENCJA przed 14.08  
**Priorytet**: Fix rozliczeń + Agent access
**Timeline**: 5 dni intensywnej pracy
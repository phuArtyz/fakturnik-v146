# 🔧 FAKTURNIK AGENT SYSTEM - DEVELOPER KNOWLEDGE BASE

**Target:** Claude Code Programming Agent  
**Project:** Extend existing invoice OCR system with multi-agent billing platform  
**Critical:** DO NOT BREAK existing functionality  

---

## 🚨 **CRITICAL PRESERVATION RULES**

### **NEVER MODIFY THESE (Core System):**
```bash
# EXISTING CORE - KEEP 100% UNCHANGED
services/google_ai.py           # Document AI + OCR logic
services/universal_parser.py    # ML parser with memory
processors/invoice_processor.py # Invoice processing workflow
utils/file_utils.py            # File operations
utils/text_utils.py            # Text processing
config/settings.py             # Google API credentials + lokale/kategorie

# EXISTING TEMPLATES - MODIFY CAREFULLY
templates/index.html            # Main upload interface (extend only)
templates/manage.html           # Admin panel (extend with tabs)
```

### **EXISTING ARCHITECTURE TO PRESERVE:**
- **Google Document AI** integration for invoice OCR
- **Universal Parser v1.4** with ML learning and memory
- **Google Sheets** integration for invoice storage
- **SystemMemory** JSON-based configuration
- **23 lokale + 10 kategorie** business data
- **Current /upload endpoint** and admin interface
- **Duplicate detection** and **proforma matching**

---

## 📊 **CURRENT SYSTEM OVERVIEW**

### **Working Production System:**
- **URL:** https://fakturnik.artyz.pl/ 
- **Server:** 134.122.80.166 (Flask on port 5000 + Nginx)
- **Status:** ✅ Full OCR invoice processing operational

### **Current File Structure:**
```
/opt/faktury-app/
├── app.py (520 lines - Flask routes only)
├── config/settings.py (23 lokale, 10 kategorie, Google creds)
├── services/ (6 modules)
│   ├── google_ai.py           # Google Document AI
│   ├── universal_parser.py    # ML parser with memory  
│   ├── google_sheets.py       # Sheets API
│   ├── google_drive.py        # Drive upload
│   ├── currency_service.py    # PLN/USD/EUR conversion
│   └── synology_storage.py    # Backup storage
├── processors/ (3 modules)
│   ├── invoice_processor.py   # Main processing logic
│   ├── payroll_processor.py   # Payroll parsing
│   └── pdf_processor.py       # PDF text extraction
├── utils/ (2 modules)
├── templates/
│   ├── index.html             # Main upload interface
│   └── manage.html            # Admin management
└── static/ (CSS/JS)
```

### **Current Endpoints (PRESERVE ALL):**
```python
# EXISTING ROUTES - DO NOT MODIFY
@app.route('/')                    # Main upload interface
@app.route('/upload', methods=['POST'])  # Invoice processing
@app.route('/save_v105', methods=['POST'])  # Save invoice to sheets
@app.route('/archive')             # Archive statistics
@app.route('/test')               # System health check
@app.route('/manage')             # Admin management panel
@app.route('/add_lokal', methods=['POST'])    # Add location
@app.route('/add_kategoria', methods=['POST']) # Add category
# ... all other existing routes
```

---

## 🎯 **NEW AGENT SYSTEM REQUIREMENTS**

### **Business Logic Overview:**
```
MONTHLY AGENT BILLING CYCLE:

1. COSTS: Extract from Google Sheets (proportional by rooms)
2. REVENUES: Import from CSV (assign by agent ID)  
3. BALANCE: Calculate (revenues - costs)
4. CUMULATIVE: Track running total across months
5. INVOICE: Generate only if cumulative > 0
6. RESET: Zero cumulative after invoice generation
```

### **Cost Allocation Formula:**
```python
# Agent has 3 rooms out of 13 total = 23.08% proportion
agent_proportion = agent_rooms / total_rooms  # 3/13 = 0.2308

# Cost allocation by category:
if category == "Czynsz franczyza":
    agent_cost = base_cost * 1.15 * agent_proportion  # Special 15% markup
else:
    agent_cost = base_cost * agent_proportion  # Standard proportion

# BILLABLE CATEGORIES (agent pays these):
BILLABLE = ["Czynsz franczyza", "Media", "Wyposażenie", "Instrumenty", "Akcesoria muzyczne"]

# NON-BILLABLE (centrala pays):
NON_BILLABLE = ["Wynagrodzenia", "ZUS", "PIT", "Koszty centrala"]
```

### **Revenue Assignment:**
```python
# CSV format from Artyz system:
# ID firmy | Wartość netto | Data sprzedaży | Kategoria
# 1        | 2500.00       | 2025-07-15     | Marża e-book
# 1        | 1200.00       | 2025-07-20     | Wynajem instrumentów

# System sums all entries by agent_id (CSV "ID firmy")
agent_revenues = sum(row["Wartość netto"] for row in csv_data if row["ID firmy"] == agent_id)
```

### **Cumulative Balance Logic:**
```python
# CRITICAL BUSINESS RULE
def calculate_cumulative_balance(agent_id, month):
    previous_cumulative = get_previous_cumulative(agent_id, month)
    current_monthly = calculate_monthly_balance(agent_id, month)
    
    cumulative = previous_cumulative + current_monthly
    
    # Invoice generation rule
    if cumulative > 0:
        generate_invoice(agent_id, amount=cumulative)
        reset_cumulative_to_zero(agent_id, month)
    
    return cumulative
```

---

## 🏗️ **IMPLEMENTATION ARCHITECTURE**

### **Data Models (JSON-based, consistent with existing):**
```python
# NEW FILES TO CREATE:
/opt/faktury-app/
├── agents.json                 # Agent profiles & authentication
├── agent_locations.json        # Agent-location assignments  
├── revenue_entries.json        # Imported revenue data
├── monthly_balances.json       # Calculated balances
├── agent_invoices.json         # Generated invoice tracking
└── generated_invoices/         # PDF files directory
```

### **Agent Data Structure:**
```json
{
  "agents": [
    {
      "id": 103,
      "name": "Jan Kowalski",
      "email": "jan.kowalski@artyz.pl",
      "password_hash": "$2b$12$...",
      "company_name": "Artyz Kraków Sp. z o.o.",
      "nip": "1234567890",
      "billing_address": "ul. Przykładowa 1, 30-001 Kraków",
      "active": true,
      "created_date": "2025-01-19T10:00:00Z"
    }
  ]
}
```

### **Location Assignment Structure:**
```json
{
  "assignments": [
    {
      "agent_id": 103,
      "location_name": "Szczecin, Felczaka 20",
      "rooms_assigned": 3,
      "rooms_total": 13,
      "proportion": 0.2308,
      "czynsz_multiplier": 1.15,
      "start_date": "2025-01-01T00:00:00Z",
      "end_date": null,
      "active": true
    }
  ]
}
```

### **Monthly Balance Structure:**
```json
{
  "balances": [
    {
      "agent_id": 103,
      "month": "2025-07",
      "total_revenues": 15000.00,
      "revenue_breakdown": {
        "marza_ebook": 12000.00,
        "wynajem_instrumentow": 2500.00,
        "sprzedaz": 500.00
      },
      "total_costs": 2600.00,
      "cost_breakdown": {
        "czynsz_franczyza": 2496.00,
        "media": 104.00
      },
      "monthly_balance": 12400.00,
      "cumulative_balance": 12400.00,
      "previous_cumulative": 0.00,
      "invoice_required": true,
      "invoice_generated": false,
      "invoice_number": null,
      "revenues_verified": false,
      "mom_growth": 7.1,
      "calculation_date": "2025-07-17T10:00:00Z"
    }
  ]
}
```

---

## 🔄 **INTEGRATION POINTS**

### **Extend Google Sheets Integration:**
```python
# ADD TO services/google_sheets.py
def extract_agent_costs(agent_id: int, month: str) -> Dict[str, float]:
    """
    Extract costs from Google Sheets for specific agent and month
    
    Process:
    1. Get agent location assignments for the month
    2. Query Google Sheets for costs in those locations
    3. Filter by billable categories only
    4. Calculate proportional allocation
    5. Apply special multipliers (1.15x for rent)
    """
    agent_assignments = get_agent_assignments(agent_id, month)
    all_costs = fetch_monthly_costs_from_sheets(month)
    
    allocated_costs = {}
    for cost_entry in all_costs:
        # Check if this location belongs to our agent
        assignment = find_assignment(agent_assignments, cost_entry['lokal'])
        if not assignment:
            continue
            
        # Check if category is billable
        if cost_entry['kategoria'] not in BILLABLE_CATEGORIES:
            continue
            
        # Calculate agent portion
        base_amount = float(cost_entry['brutto'])
        if cost_entry['kategoria'] == "Czynsz franczyza":
            allocated = base_amount * 1.15 * assignment['proportion']
        else:
            allocated = base_amount * assignment['proportion']
            
        category = cost_entry['kategoria']
        allocated_costs[category] = allocated_costs.get(category, 0) + allocated
    
    return allocated_costs
```

### **Revenue Processing Service:**
```python
# NEW FILE: services/revenue_service.py
class RevenueService:
    def import_csv_revenues(self, file_path: str, month: str) -> Dict[str, Any]:
        """
        Import revenue CSV and assign to agents
        
        CSV format expected:
        ID firmy, Wartość netto, Data sprzedaży, Kategoria, Opis
        """
        
    def assign_revenues_to_agents(self, csv_data: List[Dict]) -> Dict[int, float]:
        """
        Group revenues by agent ID (CSV "ID firmy" field)
        Return: {agent_id: total_revenue_amount}
        """
        
    def save_revenue_entries(self, revenue_data: Dict, month: str, imported_by: str):
        """Save individual revenue entries to revenue_entries.json"""
```

### **Billing Engine:**
```python
# NEW FILE: services/billing_engine.py
class BillingEngine:
    def calculate_monthly_balance(self, agent_id: int, month: str) -> Dict[str, Any]:
        """
        Calculate complete monthly balance for agent
        
        Steps:
        1. Get revenues from revenue_entries.json
        2. Calculate costs using extract_agent_costs()
        3. Calculate monthly balance
        4. Calculate cumulative balance with history
        5. Determine if invoice should be generated
        6. Calculate growth metrics (MoM, YoY)
        """
        
    def generate_invoice_if_needed(self, balance_data: Dict) -> Optional[str]:
        """
        Generate PDF invoice if cumulative balance > 0
        Return: invoice_number or None
        """
        
    def calculate_growth_metrics(self, agent_id: int, month: str) -> Dict[str, float]:
        """Calculate MoM and YoY growth percentages"""
```

---

## 🎨 **USER INTERFACE EXTENSIONS**

### **Admin Interface Enhancement (templates/manage.html):**
```html
<!-- EXTEND EXISTING TABBED INTERFACE -->
<div class="admin-tabs">
    <nav class="tab-navigation">
        <!-- EXISTING TABS (keep unchanged) -->
        <button class="tab-btn active" data-tab="categories">📂 Kategorie</button>
        <button class="tab-btn" data-tab="locations">📍 Lokale</button>
        <button class="tab-btn" data-tab="contractors">🤖 Kontrahenci</button>
        
        <!-- NEW AGENT TABS -->
        <button class="tab-btn" data-tab="agents">👥 Ajenci</button>
        <button class="tab-btn" data-tab="revenues">💰 Przychody</button>
        <button class="tab-btn" data-tab="billing">🧾 Rozliczenia</button>
        
        <!-- EXISTING SYSTEM TAB (keep) -->
        <button class="tab-btn" data-tab="system">⚙️ System</button>
    </nav>
    
    <!-- NEW TAB PANELS -->
    <div class="tab-panel" id="agents">
        <!-- Agent management interface -->
    </div>
    
    <div class="tab-panel" id="revenues">
        <!-- Revenue import and verification -->
    </div>
    
    <div class="tab-panel" id="billing">
        <!-- Monthly balance overview -->
    </div>
</div>
```

### **New Agent Dashboard (templates/agent_dashboard.html):**
```html
<div class="agent-dashboard">
    <!-- Current balance summary -->
    <div class="balance-summary">
        <h2>📊 Bilans - {{agent.name}} ({{current_month}})</h2>
        <div class="balance-cards">
            <div class="balance-card revenue">
                <span class="value">{{balance.total_revenues|currency}}</span>
                <span class="label">Przychody netto</span>
                <span class="growth {{balance.revenue_growth_class}}">{{balance.revenue_mom_growth}}%</span>
            </div>
            <div class="balance-card costs">
                <span class="value">{{balance.total_costs|currency}}</span>
                <span class="label">Koszty</span>
                <span class="growth {{balance.cost_growth_class}}">{{balance.cost_mom_growth}}%</span>
            </div>
            <div class="balance-card profit">
                <span class="value">{{balance.monthly_balance|currency}}</span>
                <span class="label">Saldo miesiąca</span>
                <span class="growth {{balance.balance_growth_class}}">{{balance.balance_mom_growth}}%</span>
            </div>
            <div class="balance-card cumulative">
                <span class="value">{{balance.cumulative_balance|currency}}</span>
                <span class="label">Saldo narastające</span>
                <span class="status {{balance.invoice_status_class}}">{{balance.invoice_status}}</span>
            </div>
        </div>
    </div>
    
    <!-- Detailed breakdowns -->
    <div class="breakdown-section">
        <div class="breakdown-panel">
            <h3>💰 Przychody - Szczegóły</h3>
            <!-- Revenue breakdown table -->
        </div>
        
        <div class="breakdown-panel">
            <h3>📋 Koszty - Szczegóły</h3>
            <!-- Cost breakdown with calculations shown -->
        </div>
    </div>
    
    <!-- Invoice section -->
    {% if balance.invoice_required %}
    <div class="invoice-section">
        <h3>🧾 Faktura do wystawienia</h3>
        <div class="invoice-card">
            <p>Kwota: {{balance.cumulative_balance|currency}}</p>
            {% if balance.invoice_generated %}
                <button onclick="downloadInvoice()">📥 Pobierz PDF</button>
            {% else %}
                <p>Faktura zostanie wygenerowana automatycznie</p>
            {% endif %}
        </div>
    </div>
    {% endif %}
</div>
```

---

## 🔗 **NEW ROUTES TO IMPLEMENT**

### **Agent Authentication:**
```python
# ADD TO app.py
@app.route('/agent/login', methods=['GET', 'POST'])
def agent_login():
    """Agent login page and authentication"""
    
@app.route('/agent/logout')
def agent_logout():
    """Agent logout"""
    
@app.route('/agent/<int:agent_id>')
@require_agent_auth
def agent_dashboard(agent_id):
    """Agent personal dashboard"""
```

### **Agent Management (Admin only):**
```python
@app.route('/admin/agents', methods=['GET'])
@require_admin_auth  
def list_agents():
    """List all agents for admin"""
    
@app.route('/admin/agents', methods=['POST'])
@require_admin_auth
def create_agent():
    """Create new agent"""
    
@app.route('/admin/agents/<int:agent_id>', methods=['PUT'])
@require_admin_auth
def update_agent(agent_id):
    """Update agent details"""
    
@app.route('/admin/agents/<int:agent_id>/locations', methods=['POST'])
@require_admin_auth
def assign_agent_location(agent_id):
    """Assign location to agent"""
```

### **Revenue Management:**
```python
@app.route('/admin/revenues/import', methods=['POST'])
@require_admin_auth
def import_revenues():
    """Import revenue CSV file"""
    
@app.route('/admin/revenues/<int:agent_id>/<string:month>', methods=['GET'])
@require_admin_auth
def get_agent_revenues(agent_id, month):
    """Get revenue details for agent/month"""
    
@app.route('/agent/<int:agent_id>/revenues/<string:month>/verify', methods=['POST'])
@require_agent_auth
def verify_revenues(agent_id, month):
    """Agent verifies their revenue data"""
```

### **Billing Operations:**
```python
@app.route('/admin/billing/calculate/<string:month>', methods=['POST'])
@require_admin_auth
def calculate_monthly_balances(month):
    """Calculate balances for all agents for given month"""
    
@app.route('/admin/billing/invoices/generate', methods=['POST'])
@require_admin_auth
def generate_invoices():
    """Generate invoices for all positive balances"""
    
@app.route('/agent/<int:agent_id>/invoice/<string:invoice_number>/download')
@require_agent_auth
def download_invoice(agent_id, invoice_number):
    """Download agent's invoice PDF"""
```

---

## 📦 **DEPLOYMENT CONSIDERATIONS**

### **New Dependencies to Add:**
```bash
# Add to requirements.txt
bcrypt>=3.2.0           # Password hashing
reportlab>=3.6.0        # PDF generation
python-dateutil>=2.8.2  # Date processing
pandas>=1.5.0           # CSV processing (optional)
```

### **New Directories to Create:**
```bash
mkdir -p /opt/faktury-app/generated_invoices
mkdir -p /opt/faktury-app/temp_uploads
```

### **File Permissions:**
```bash
# Ensure write permissions for new JSON files
chown faktury:faktury /opt/faktury-app/*.json
chmod 644 /opt/faktury-app/*.json
```

### **Backup Strategy:**
```bash
# Include new files in backup routine
agent_data_files=(
    "agents.json"
    "agent_locations.json" 
    "revenue_entries.json"
    "monthly_balances.json"
    "agent_invoices.json"
)
```

---

## ⚠️ **CRITICAL IMPLEMENTATION NOTES**

### **1. Data Consistency:**
```python
# ALWAYS validate agent IDs exist before operations
def validate_agent_exists(agent_id: int) -> bool:
    agents = load_agents()
    return any(agent['id'] == agent_id for agent in agents['agents'])

# ALWAYS check location assignments are valid
def validate_location_assignment(agent_id: int, location: str, month: str) -> bool:
    assignments = load_agent_locations()
    # Check if assignment exists and is active for the month
```

### **2. Error Handling:**
```python
# Graceful degradation - if agent system fails, preserve existing functionality
try:
    agent_balance = calculate_monthly_balance(agent_id, month)
except Exception as e:
    logger.error(f"Agent billing error: {e}")
    # Continue with existing invoice processing
    return process_regular_invoice(invoice_data)
```

### **3. Performance Considerations:**
```python
# Cache frequently accessed data
@lru_cache(maxsize=128)
def get_agent_assignments(agent_id: int, month: str):
    """Cache agent assignments to avoid repeated file reads"""
    
# Optimize Google Sheets queries
def get_costs_for_locations(locations: List[str], month: str):
    """Query only relevant locations, not entire sheet"""
```

### **4. Security:**
```python
# Simple authentication for MVP
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

# Session management
def create_agent_session(agent_id: int) -> str:
    session_id = secrets.token_urlsafe(32)
    # Store session in memory or Redis
    return session_id
```

---

## 🧪 **TESTING STRATEGY**

### **Unit Tests for New Components:**
```python
# Test cost allocation logic
def test_cost_allocation():
    assert calculate_agent_cost("Czynsz franczyza", 1000, 0.2308) == 265.42
    assert calculate_agent_cost("Media", 1000, 0.2308) == 230.80

# Test revenue assignment
def test_revenue_assignment():
    csv_data = [
        {"ID firmy": 1, "Wartość netto": 2500.00},
        {"ID firmy": 1, "Wartość netto": 1200.00},
        {"ID firmy": 2, "Wartość netto": 3000.00}
    ]
    revenues = assign_revenues_to_agents(csv_data)
    assert revenues[1] == 3700.00
    assert revenues[2] == 3000.00

# Test cumulative balance logic
def test_cumulative_balance():
    # Test invoice generation when cumulative > 0
    # Test cumulative reset after invoice
    # Test negative cumulative handling
```

### **Integration Tests:**
```python
# Test full monthly cycle
def test_monthly_billing_cycle():
    # 1. Import revenues
    # 2. Calculate costs
    # 3. Generate balances
    # 4. Create invoices
    # 5. Verify all data consistency

# Test existing system not broken
def test_existing_invoice_processing():
    # Ensure all existing endpoints still work
    # Verify Google Sheets integration unchanged
    # Check Universal Parser functionality preserved
```

---

## 🚀 **IMPLEMENTATION PHASES**

### **Phase 1: Foundation (Week 1-2)**
1. Create data models (JSON structures)
2. Implement basic authentication
3. Add agent management to admin panel
4. Extend manage.html with new tabs

### **Phase 2: Core Logic (Week 3-4)**
1. Implement cost allocation from Google Sheets
2. Create revenue import system
3. Build billing engine with cumulative logic
4. Add agent dashboard routes

### **Phase 3: Interface & Testing (Week 5-6)**
1. Complete agent dashboard UI
2. Add invoice generation (PDF)
3. Implement email notifications
4. Comprehensive testing

### **Phase 4: Production (Week 7)**
1. Performance optimization
2. Security hardening  
3. Deployment and monitoring
4. User training and documentation

---

## 📝 **FINAL REMINDERS**

### **DO:**
- ✅ Preserve all existing functionality
- ✅ Follow existing code patterns and structure
- ✅ Use JSON files for data storage (consistent with current system)
- ✅ Implement proper error handling and logging
- ✅ Test thoroughly before deployment

### **DON'T:**
- ❌ Modify core OCR/parsing components
- ❌ Change existing Google API integrations
- ❌ Break current admin workflows
- ❌ Introduce complex dependencies unnecessarily
- ❌ Remove or rename existing endpoints

### **BUSINESS RULES (CRITICAL):**
- Cumulative balance determines invoice generation
- Rent costs have 1.15x multiplier
- Only billable categories are charged to agents
- Agent proportion based on room count
- Invoice generation resets cumulative to zero

**Success Criteria:** Existing system works exactly as before + new agent billing system operational
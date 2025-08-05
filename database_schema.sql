-- FAKTURY MAIN DATABASE SCHEMA
-- Docelowa struktura po pełnej migracji

-- 1. USERS (z data/users.json)
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    email TEXT,
    full_name TEXT,
    permissions TEXT, -- JSON array
    active BOOLEAN DEFAULT 1,
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. AGENTS (z system_memory.json -> ajenci)
CREATE TABLE agents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT,
    city TEXT,
    active BOOLEAN DEFAULT 1,
    billing_mode TEXT DEFAULT 'separate', -- separate/consolidated
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. LOCATIONS (z system_memory.json -> business_data.lokale)
CREATE TABLE locations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    address TEXT,
    rooms_count INTEGER DEFAULT 0,
    active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. CATEGORIES (z system_memory.json -> business_data.kategorie)  
CREATE TABLE categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    cost_type TEXT, -- Stały/Zmienny
    multiplier REAL DEFAULT 1.0,
    active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. AGENT_LOCATIONS (relacja many-to-many)
CREATE TABLE agent_locations (
    agent_id INTEGER,
    location_id INTEGER,
    PRIMARY KEY (agent_id, location_id),
    FOREIGN KEY (agent_id) REFERENCES agents(id),
    FOREIGN KEY (location_id) REFERENCES locations(id)
);

-- 6. AGENT_BUSINESS_UNITS (z system_memory.json -> ajenci[].businessUnits)
CREATE TABLE agent_business_units (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER,
    name TEXT NOT NULL,
    location_id INTEGER,
    active BOOLEAN DEFAULT 1,
    FOREIGN KEY (agent_id) REFERENCES agents(id),
    FOREIGN KEY (location_id) REFERENCES locations(id)
);

-- 7. AI_LEARNING (z fakturnik.json)
CREATE TABLE ai_learning (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nip TEXT NOT NULL,
    kontrahent TEXT,
    kategoria TEXT,
    lokal TEXT,
    status_platnosci TEXT,
    count INTEGER DEFAULT 1,
    last_used TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 8. MONTHLY_BALANCES (z monthly_balances.json)
CREATE TABLE monthly_balances (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER,
    period TEXT, -- '15.06.25-14.07.25'
    total_revenue REAL DEFAULT 0,
    total_costs REAL DEFAULT 0,
    balance REAL DEFAULT 0,
    calculated_at TIMESTAMP,
    FOREIGN KEY (agent_id) REFERENCES agents(id)
);

-- 9. REVENUE_ENTRIES (z revenue_entries.json)
CREATE TABLE revenue_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER,
    amount REAL,
    description TEXT,
    entry_date DATE,
    period TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (agent_id) REFERENCES agents(id)
);

-- 10. FAKTURY - już istnieje, może wymagać małych zmian

-- 11. DROPZONE_FILES - już istnieje

-- INDEKSY dla wydajności
CREATE INDEX idx_agents_active ON agents(active);
CREATE INDEX idx_locations_active ON locations(active);
CREATE INDEX idx_ai_learning_nip ON ai_learning(nip);
CREATE INDEX idx_monthly_balances_agent_period ON monthly_balances(agent_id, period);
CREATE INDEX idx_revenue_entries_agent_period ON revenue_entries(agent_id, period);

-- TRIGGERY dla updated_at
CREATE TRIGGER update_agents_timestamp 
    AFTER UPDATE ON agents
    FOR EACH ROW
    BEGIN
        UPDATE agents SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
    END;

-- (podobne triggery dla innych tabel...)

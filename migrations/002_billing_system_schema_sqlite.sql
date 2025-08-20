-- ARTYZ BILLING SYSTEM - SQLite Compatible Schema
-- Migration 002: Create new billing tables (SQLite compatible)
-- Created: 2025-08-15
-- Author: Claude Code based on Artyz business requirements

-- ============================================================================
-- BUSINESS ENTITIES (FIRMS) - Core of the billing system
-- ============================================================================
CREATE TABLE IF NOT EXISTS business_entities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id TEXT UNIQUE NOT NULL, -- From Artyx4.0 API
    name TEXT NOT NULL,
    nip TEXT,
    agent_id INTEGER NOT NULL,
    billing_preference TEXT DEFAULT 'separate' CHECK(billing_preference IN ('separate', 'combined')),
    active INTEGER DEFAULT 1 CHECK(active IN (0, 1)),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT,
    
    FOREIGN KEY (agent_id) REFERENCES agents(id) ON DELETE CASCADE
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_business_entities_external_id ON business_entities(external_id);
CREATE INDEX IF NOT EXISTS idx_business_entities_agent_id ON business_entities(agent_id);
CREATE INDEX IF NOT EXISTS idx_business_entities_active ON business_entities(active);

-- ============================================================================
-- ENHANCED LOCATIONS - Locations with cost tracking
-- ============================================================================
CREATE TABLE IF NOT EXISTS locations_enhanced (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    address TEXT,
    city TEXT NOT NULL,
    total_rooms INTEGER NOT NULL DEFAULT 1,
    
    -- Monthly base costs
    monthly_rent REAL DEFAULT 0.00,
    monthly_utilities REAL DEFAULT 0.00,
    monthly_maintenance REAL DEFAULT 0.00,
    monthly_other REAL DEFAULT 0.00,
    
    -- Location metadata
    floor_area_sqm REAL, -- Square meters
    parking_spaces INTEGER DEFAULT 0,
    accessibility_features TEXT,
    
    -- Status and tracking
    active INTEGER DEFAULT 1 CHECK(active IN (0, 1)),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT,
    
    CHECK(total_rooms > 0),
    CHECK(monthly_rent >= 0),
    CHECK(monthly_utilities >= 0)
);

CREATE INDEX IF NOT EXISTS idx_locations_enhanced_city ON locations_enhanced(city);
CREATE INDEX IF NOT EXISTS idx_locations_enhanced_active ON locations_enhanced(active);

-- ============================================================================
-- FIRM-LOCATION ASSIGNMENTS - Which firm uses which location
-- ============================================================================
CREATE TABLE IF NOT EXISTS firm_location_assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_entity_id INTEGER NOT NULL,
    location_id INTEGER NOT NULL,
    
    -- Room usage
    rooms_used REAL NOT NULL, -- Allow fractional rooms (2.5 rooms)
    assignment_percentage REAL NOT NULL, -- Auto-calculated based on rooms_used/total_rooms
    
    -- Time period
    start_date DATE NOT NULL,
    end_date DATE NULL, -- NULL = still active
    
    -- Additional info
    monthly_fixed_cost REAL DEFAULT 0.00, -- Optional fixed cost per month
    cost_sharing_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (business_entity_id) REFERENCES business_entities(id) ON DELETE CASCADE,
    FOREIGN KEY (location_id) REFERENCES locations_enhanced(id) ON DELETE CASCADE,
    
    CHECK(rooms_used > 0),
    CHECK(assignment_percentage BETWEEN 0.01 AND 100.00),
    CHECK(monthly_fixed_cost >= 0)
);

CREATE INDEX IF NOT EXISTS idx_firm_location_assignments_entity ON firm_location_assignments(business_entity_id);
CREATE INDEX IF NOT EXISTS idx_firm_location_assignments_location ON firm_location_assignments(location_id);
CREATE INDEX IF NOT EXISTS idx_firm_location_assignments_active ON firm_location_assignments(end_date);

-- ============================================================================
-- REVENUE ENTRIES - Revenue per business entity per period
-- ============================================================================
CREATE TABLE IF NOT EXISTS revenue_entries_enhanced (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    business_entity_id INTEGER NOT NULL,
    period_code TEXT NOT NULL, -- Format: "15.07.25-14.08.25"
    
    -- Revenue breakdown
    subscription_revenue REAL DEFAULT 0.00,
    additional_revenue REAL DEFAULT 0.00,
    total_revenue REAL NOT NULL,
    
    -- Source tracking
    revenue_type TEXT DEFAULT 'subscriptions',
    source_csv_id TEXT, -- Reference to imported CSV
    external_reference TEXT, -- Reference in external system
    
    -- Import metadata
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    imported_by TEXT,
    validation_status TEXT DEFAULT 'pending' CHECK(validation_status IN ('pending', 'validated', 'error')),
    validation_notes TEXT,
    
    FOREIGN KEY (business_entity_id) REFERENCES business_entities(id) ON DELETE CASCADE,
    
    CHECK(total_revenue >= 0),
    CHECK(subscription_revenue >= 0),
    CHECK(additional_revenue >= 0),
    UNIQUE(business_entity_id, period_code)
);

CREATE INDEX IF NOT EXISTS idx_revenue_entries_enhanced_entity ON revenue_entries_enhanced(business_entity_id);
CREATE INDEX IF NOT EXISTS idx_revenue_entries_enhanced_period ON revenue_entries_enhanced(period_code);
CREATE INDEX IF NOT EXISTS idx_revenue_entries_enhanced_status ON revenue_entries_enhanced(validation_status);

-- ============================================================================
-- COST ALLOCATIONS - How costs are distributed to business entities
-- ============================================================================
CREATE TABLE IF NOT EXISTS cost_allocations_enhanced (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Source invoice
    invoice_id INTEGER NOT NULL,
    invoice_amount REAL NOT NULL,
    category_name TEXT NOT NULL,
    category_multiplier REAL NOT NULL DEFAULT 1.00,
    category_billing_type TEXT NOT NULL, -- 'Ajent', 'Remont', 'Brak'
    
    -- Target allocation
    business_entity_id INTEGER NOT NULL,
    location_id INTEGER NOT NULL,
    
    -- Allocation calculation
    allocated_amount REAL NOT NULL, -- Final amount after multiplier and percentage
    base_amount REAL NOT NULL, -- Original amount before multiplier
    multiplied_amount REAL NOT NULL, -- Amount after category multiplier
    allocation_percentage REAL NOT NULL, -- Percentage of location usage
    
    -- Allocation method
    allocation_method TEXT DEFAULT 'room_based' CHECK(allocation_method IN ('room_based', 'manual', 'equal', 'fixed')),
    allocation_notes TEXT,
    
    -- Period and metadata
    period_code TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    allocated_by TEXT,
    
    FOREIGN KEY (invoice_id) REFERENCES faktury(id) ON DELETE CASCADE,
    FOREIGN KEY (business_entity_id) REFERENCES business_entities(id) ON DELETE CASCADE,
    FOREIGN KEY (location_id) REFERENCES locations_enhanced(id) ON DELETE CASCADE,
    
    CHECK(allocated_amount >= 0),
    CHECK(base_amount >= 0),
    CHECK(multiplied_amount >= 0),
    CHECK(allocation_percentage BETWEEN 0.01 AND 100.00),
    CHECK(category_multiplier > 0),
    CHECK(invoice_amount >= 0)
);

CREATE INDEX IF NOT EXISTS idx_cost_allocations_enhanced_invoice ON cost_allocations_enhanced(invoice_id);
CREATE INDEX IF NOT EXISTS idx_cost_allocations_enhanced_entity ON cost_allocations_enhanced(business_entity_id);
CREATE INDEX IF NOT EXISTS idx_cost_allocations_enhanced_location ON cost_allocations_enhanced(location_id);
CREATE INDEX IF NOT EXISTS idx_cost_allocations_enhanced_period ON cost_allocations_enhanced(period_code);
CREATE INDEX IF NOT EXISTS idx_cost_allocations_enhanced_billing_type ON cost_allocations_enhanced(category_billing_type);

-- ============================================================================
-- AGENT BILLING SUMMARIES - Final billing calculations per agent per period
-- ============================================================================
CREATE TABLE IF NOT EXISTS agent_billing_summaries_enhanced (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER NOT NULL,
    period_code TEXT NOT NULL,
    
    -- Financial summary
    total_revenue REAL NOT NULL DEFAULT 0.00,
    total_costs REAL NOT NULL DEFAULT 0.00,
    monthly_balance REAL NOT NULL DEFAULT 0.00, -- revenue - costs for this month
    
    -- Cumulative tracking (KEY FEATURE for Artyz)
    previous_cumulative REAL NOT NULL DEFAULT 0.00, -- Carried forward from previous month
    current_cumulative REAL NOT NULL DEFAULT 0.00, -- previous + monthly_balance
    
    -- Agent preferences and metadata
    billing_preference TEXT DEFAULT 'separate' CHECK(billing_preference IN ('separate', 'combined')),
    firm_count INTEGER NOT NULL DEFAULT 0,
    locations_count INTEGER NOT NULL DEFAULT 0,
    
    -- Invoice status
    invoice_required INTEGER NOT NULL DEFAULT 0 CHECK(invoice_required IN (0, 1)), -- TRUE when current_cumulative > 0
    invoice_generated INTEGER NOT NULL DEFAULT 0 CHECK(invoice_generated IN (0, 1)),
    invoice_number TEXT,
    invoice_date DATE,
    
    -- Detailed breakdown (JSON format)
    calculation_details TEXT, -- JSON: Per-firm breakdown if billing_preference = 'separate'
    cost_breakdown TEXT, -- JSON: Cost categories breakdown
    revenue_breakdown TEXT, -- JSON: Revenue sources breakdown
    
    -- Calculation metadata
    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    calculated_by TEXT,
    calculation_version TEXT DEFAULT 'v1.0',
    validation_status TEXT DEFAULT 'draft' CHECK(validation_status IN ('draft', 'validated', 'finalized')),
    
    FOREIGN KEY (agent_id) REFERENCES agents(id) ON DELETE CASCADE,
    
    CHECK(total_revenue >= 0),
    CHECK(total_costs >= 0),
    CHECK(firm_count >= 0),
    CHECK(locations_count >= 0),
    UNIQUE(agent_id, period_code)
);

CREATE INDEX IF NOT EXISTS idx_agent_billing_summaries_enhanced_agent ON agent_billing_summaries_enhanced(agent_id);
CREATE INDEX IF NOT EXISTS idx_agent_billing_summaries_enhanced_period ON agent_billing_summaries_enhanced(period_code);
CREATE INDEX IF NOT EXISTS idx_agent_billing_summaries_enhanced_invoice_required ON agent_billing_summaries_enhanced(invoice_required);
CREATE INDEX IF NOT EXISTS idx_agent_billing_summaries_enhanced_status ON agent_billing_summaries_enhanced(validation_status);

-- ============================================================================
-- BILLING AUDIT LOG - Track all billing calculations and changes
-- ============================================================================
CREATE TABLE IF NOT EXISTS billing_audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- What was changed
    table_name TEXT NOT NULL,
    record_id INTEGER NOT NULL,
    action_type TEXT NOT NULL CHECK(action_type IN ('INSERT', 'UPDATE', 'DELETE', 'CALCULATE')),
    
    -- Who and when
    user_id TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Details
    old_values TEXT, -- JSON
    new_values TEXT, -- JSON
    change_reason TEXT,
    
    -- Context
    period_code TEXT,
    agent_id INTEGER,
    business_entity_id INTEGER,
    
    -- System info
    ip_address TEXT,
    user_agent TEXT
);

CREATE INDEX IF NOT EXISTS idx_billing_audit_log_table ON billing_audit_log(table_name, record_id);
CREATE INDEX IF NOT EXISTS idx_billing_audit_log_timestamp ON billing_audit_log(timestamp);
CREATE INDEX IF NOT EXISTS idx_billing_audit_log_period ON billing_audit_log(period_code);

-- ============================================================================
-- MIGRATION TRACKING
-- ============================================================================
CREATE TABLE IF NOT EXISTS billing_migrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    migration_name TEXT NOT NULL UNIQUE,
    executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    execution_time_ms INTEGER,
    status TEXT DEFAULT 'success' CHECK(status IN ('success', 'failed', 'rolled_back')),
    notes TEXT
);

-- Record this migration
INSERT INTO billing_migrations (migration_name, notes) 
VALUES ('002_billing_system_schema_sqlite', 'SQLite compatible billing system schema with business entities, locations, cost allocations, and agent summaries');

-- ============================================================================
-- VIEWS FOR EASY QUERYING
-- ============================================================================

-- View: Current active firm assignments
CREATE VIEW IF NOT EXISTS v_active_firm_assignments AS
SELECT 
    fla.*,
    be.name as firm_name,
    be.external_id,
    le.name as location_name,
    le.city,
    le.total_rooms
FROM firm_location_assignments fla
JOIN business_entities be ON fla.business_entity_id = be.id
JOIN locations_enhanced le ON fla.location_id = le.id
WHERE fla.end_date IS NULL 
  AND be.active = 1 
  AND le.active = 1;

-- View: Latest billing summaries with agent info
CREATE VIEW IF NOT EXISTS v_latest_billing_summaries AS
SELECT 
    abs.*,
    (a.firstName || ' ' || a.lastName) as agent_full_name,
    a.city as agent_city,
    a.email
FROM agent_billing_summaries_enhanced abs
JOIN agents a ON abs.agent_id = a.id;

-- View: Cost allocation summary by category
CREATE VIEW IF NOT EXISTS v_cost_allocation_summary AS
SELECT 
    period_code,
    category_name,
    category_billing_type,
    COUNT(*) as allocation_count,
    SUM(base_amount) as total_base_amount,
    SUM(allocated_amount) as total_allocated_amount,
    AVG(category_multiplier) as avg_multiplier
FROM cost_allocations_enhanced
GROUP BY period_code, category_name, category_billing_type;

-- ============================================================================
-- TRIGGERS FOR DATA INTEGRITY
-- ============================================================================

-- Trigger: Update assignment percentage when rooms_used changes
CREATE TRIGGER IF NOT EXISTS trg_update_assignment_percentage
AFTER INSERT ON firm_location_assignments
FOR EACH ROW
BEGIN
    UPDATE firm_location_assignments 
    SET assignment_percentage = (
        NEW.rooms_used * 100.0 / (
            SELECT total_rooms 
            FROM locations_enhanced 
            WHERE id = NEW.location_id
        )
    )
    WHERE id = NEW.id;
END;

-- Enable foreign key constraints
PRAGMA foreign_keys = ON;

-- ============================================================================
-- SAMPLE DATA FOR TESTING (Optional)
-- ============================================================================

-- Add some sample locations
INSERT OR IGNORE INTO locations_enhanced (name, city, total_rooms, monthly_rent, monthly_utilities) VALUES
('Artyz Centrum Warszawa', 'Warszawa', 4, 8000.00, 1500.00),
('Artyz Mokotów', 'Warszawa', 3, 6000.00, 1200.00),
('Artyz Kraków Stare Miasto', 'Kraków', 5, 7500.00, 1300.00);

-- Migration completed successfully
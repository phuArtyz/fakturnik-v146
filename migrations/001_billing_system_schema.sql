-- ARTYZ BILLING SYSTEM - COMPLETE DATABASE SCHEMA
-- Migration 001: Create new billing tables
-- Created: 2025-08-15
-- Author: Claude Code based on Artyz business requirements

-- ============================================================================
-- BUSINESS ENTITIES (FIRMS) - Core of the billing system
-- ============================================================================
CREATE TABLE IF NOT EXISTS business_entities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id VARCHAR(50) UNIQUE NOT NULL, -- From Artyx4.0 API
    name VARCHAR(200) NOT NULL,
    nip VARCHAR(20),
    agent_id INTEGER NOT NULL,
    billing_preference ENUM('separate', 'combined') DEFAULT 'separate',
    active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT,
    
    FOREIGN KEY (agent_id) REFERENCES agents(id) ON DELETE CASCADE,
    UNIQUE(external_id, agent_id) -- Same external_id can't be used by same agent twice
);

-- Index for fast lookups
CREATE INDEX IF NOT EXISTS idx_business_entities_external_id ON business_entities(external_id);
CREATE INDEX IF NOT EXISTS idx_business_entities_agent_id ON business_entities(agent_id);
CREATE INDEX IF NOT EXISTS idx_business_entities_active ON business_entities(active);

-- ============================================================================
-- ENHANCED LOCATIONS - Locations with cost tracking
-- ============================================================================
CREATE TABLE IF NOT EXISTS locations_enhanced (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(200) NOT NULL,
    address VARCHAR(300),
    city VARCHAR(100) NOT NULL,
    total_rooms INTEGER NOT NULL DEFAULT 1,
    
    -- Monthly base costs
    monthly_rent DECIMAL(10,2) DEFAULT 0.00,
    monthly_utilities DECIMAL(10,2) DEFAULT 0.00,
    monthly_maintenance DECIMAL(10,2) DEFAULT 0.00,
    monthly_other DECIMAL(10,2) DEFAULT 0.00,
    
    -- Location metadata
    floor_area_sqm DECIMAL(8,2), -- Square meters
    parking_spaces INTEGER DEFAULT 0,
    accessibility_features TEXT,
    
    -- Status and tracking
    active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT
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
    rooms_used DECIMAL(4,2) NOT NULL, -- Allow fractional rooms (2.5 rooms)
    assignment_percentage DECIMAL(5,2) NOT NULL, -- Auto-calculated based on rooms_used/total_rooms
    
    -- Time period
    start_date DATE NOT NULL,
    end_date DATE NULL, -- NULL = still active
    
    -- Additional info
    monthly_fixed_cost DECIMAL(10,2) DEFAULT 0.00, -- Optional fixed cost per month
    cost_sharing_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (business_entity_id) REFERENCES business_entities(id) ON DELETE CASCADE,
    FOREIGN KEY (location_id) REFERENCES locations_enhanced(id) ON DELETE CASCADE,
    
    -- Ensure no overlapping assignments for same firm
    UNIQUE(business_entity_id, location_id, start_date),
    
    -- Validate room usage
    CHECK(rooms_used > 0),
    CHECK(assignment_percentage BETWEEN 0.01 AND 100.00)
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
    period_code VARCHAR(20) NOT NULL, -- Format: "15.07.25-14.08.25"
    
    -- Revenue breakdown
    subscription_revenue DECIMAL(10,2) DEFAULT 0.00,
    additional_revenue DECIMAL(10,2) DEFAULT 0.00,
    total_revenue DECIMAL(10,2) NOT NULL,
    
    -- Source tracking
    revenue_type VARCHAR(50) DEFAULT 'subscriptions',
    source_csv_id VARCHAR(50), -- Reference to imported CSV
    external_reference VARCHAR(100), -- Reference in external system
    
    -- Import metadata
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    imported_by VARCHAR(100),
    validation_status ENUM('pending', 'validated', 'error') DEFAULT 'pending',
    validation_notes TEXT,
    
    FOREIGN KEY (business_entity_id) REFERENCES business_entities(id) ON DELETE CASCADE,
    UNIQUE(business_entity_id, period_code), -- One revenue entry per entity per period
    
    CHECK(total_revenue >= 0),
    CHECK(subscription_revenue >= 0),
    CHECK(additional_revenue >= 0)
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
    invoice_amount DECIMAL(10,2) NOT NULL,
    category_name VARCHAR(100) NOT NULL,
    category_multiplier DECIMAL(4,2) NOT NULL DEFAULT 1.00,
    
    -- Target allocation
    business_entity_id INTEGER NOT NULL,
    location_id INTEGER NOT NULL,
    
    -- Allocation calculation
    allocated_amount DECIMAL(10,2) NOT NULL, -- Final amount after multiplier and percentage
    base_amount DECIMAL(10,2) NOT NULL, -- Original amount before multiplier
    multiplied_amount DECIMAL(10,2) NOT NULL, -- Amount after category multiplier
    allocation_percentage DECIMAL(5,2) NOT NULL, -- Percentage of location usage
    
    -- Allocation method
    allocation_method ENUM('room_based', 'manual', 'equal', 'fixed') DEFAULT 'room_based',
    allocation_notes TEXT,
    
    -- Period and metadata
    period_code VARCHAR(20) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    allocated_by VARCHAR(100),
    
    FOREIGN KEY (invoice_id) REFERENCES faktury(id) ON DELETE CASCADE,
    FOREIGN KEY (business_entity_id) REFERENCES business_entities(id) ON DELETE CASCADE,
    FOREIGN KEY (location_id) REFERENCES locations_enhanced(id) ON DELETE CASCADE,
    
    CHECK(allocated_amount >= 0),
    CHECK(base_amount >= 0),
    CHECK(multiplied_amount >= 0),
    CHECK(allocation_percentage BETWEEN 0.01 AND 100.00),
    CHECK(category_multiplier > 0)
);

CREATE INDEX IF NOT EXISTS idx_cost_allocations_enhanced_invoice ON cost_allocations_enhanced(invoice_id);
CREATE INDEX IF NOT EXISTS idx_cost_allocations_enhanced_entity ON cost_allocations_enhanced(business_entity_id);
CREATE INDEX IF NOT EXISTS idx_cost_allocations_enhanced_location ON cost_allocations_enhanced(location_id);
CREATE INDEX IF NOT EXISTS idx_cost_allocations_enhanced_period ON cost_allocations_enhanced(period_code);

-- ============================================================================
-- AGENT BILLING SUMMARIES - Final billing calculations per agent per period
-- ============================================================================
CREATE TABLE IF NOT EXISTS agent_billing_summaries_enhanced (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER NOT NULL,
    period_code VARCHAR(20) NOT NULL,
    
    -- Financial summary
    total_revenue DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    total_costs DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    monthly_balance DECIMAL(10,2) NOT NULL DEFAULT 0.00, -- revenue - costs for this month
    
    -- Cumulative tracking (KEY FEATURE for Artyz)
    previous_cumulative DECIMAL(10,2) NOT NULL DEFAULT 0.00, -- Carried forward from previous month
    current_cumulative DECIMAL(10,2) NOT NULL DEFAULT 0.00, -- previous + monthly_balance
    
    -- Agent preferences and metadata
    billing_preference ENUM('separate', 'combined') DEFAULT 'separate',
    firm_count INTEGER NOT NULL DEFAULT 0,
    locations_count INTEGER NOT NULL DEFAULT 0,
    
    -- Invoice status
    invoice_required BOOLEAN NOT NULL DEFAULT 0, -- TRUE when current_cumulative > 0
    invoice_generated BOOLEAN NOT NULL DEFAULT 0,
    invoice_number VARCHAR(100),
    invoice_date DATE,
    
    -- Detailed breakdown (JSON format)
    calculation_details JSON, -- Per-firm breakdown if billing_preference = 'separate'
    cost_breakdown JSON, -- Cost categories breakdown
    revenue_breakdown JSON, -- Revenue sources breakdown
    
    -- Calculation metadata
    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    calculated_by VARCHAR(100),
    calculation_version VARCHAR(20) DEFAULT 'v1.0',
    validation_status ENUM('draft', 'validated', 'finalized') DEFAULT 'draft',
    
    FOREIGN KEY (agent_id) REFERENCES agents(id) ON DELETE CASCADE,
    UNIQUE(agent_id, period_code), -- One summary per agent per period
    
    CHECK(total_revenue >= 0),
    CHECK(total_costs >= 0),
    CHECK(firm_count >= 0),
    CHECK(locations_count >= 0)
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
    table_name VARCHAR(50) NOT NULL,
    record_id INTEGER NOT NULL,
    action_type ENUM('INSERT', 'UPDATE', 'DELETE', 'CALCULATE') NOT NULL,
    
    -- Who and when
    user_id VARCHAR(100),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Details
    old_values JSON,
    new_values JSON,
    change_reason VARCHAR(200),
    
    -- Context
    period_code VARCHAR(20),
    agent_id INTEGER,
    business_entity_id INTEGER,
    
    -- System info
    ip_address VARCHAR(45),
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
    migration_name VARCHAR(100) NOT NULL UNIQUE,
    executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    execution_time_ms INTEGER,
    status ENUM('success', 'failed', 'rolled_back') DEFAULT 'success',
    notes TEXT
);

-- Record this migration
INSERT INTO billing_migrations (migration_name, notes) 
VALUES ('001_billing_system_schema', 'Initial billing system schema with business entities, locations, cost allocations, and agent summaries');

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
    a.firstName,
    a.lastName,
    a.city as agent_city,
    a.email
FROM agent_billing_summaries_enhanced abs
JOIN agents a ON abs.agent_id = a.id
WHERE abs.period_code = (
    SELECT MAX(period_code) 
    FROM agent_billing_summaries_enhanced 
    WHERE agent_id = abs.agent_id
);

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

-- Trigger: Audit log for billing summaries changes
CREATE TRIGGER IF NOT EXISTS trg_audit_billing_summaries
AFTER UPDATE ON agent_billing_summaries_enhanced
FOR EACH ROW
BEGIN
    INSERT INTO billing_audit_log (
        table_name, record_id, action_type, 
        old_values, new_values, 
        period_code, agent_id
    ) VALUES (
        'agent_billing_summaries_enhanced', NEW.id, 'UPDATE',
        json_object(
            'total_revenue', OLD.total_revenue,
            'total_costs', OLD.total_costs,
            'current_cumulative', OLD.current_cumulative,
            'invoice_required', OLD.invoice_required
        ),
        json_object(
            'total_revenue', NEW.total_revenue,
            'total_costs', NEW.total_costs,
            'current_cumulative', NEW.current_cumulative,
            'invoice_required', NEW.invoice_required
        ),
        NEW.period_code, NEW.agent_id
    );
END;

-- ============================================================================
-- SAMPLE DATA VALIDATION QUERIES
-- ============================================================================

-- Check for orphaned records
-- SELECT 'Orphaned business entities' as check_name, COUNT(*) as count 
-- FROM business_entities be 
-- LEFT JOIN agents a ON be.agent_id = a.id 
-- WHERE a.id IS NULL;

-- Check for invalid room assignments
-- SELECT 'Invalid room assignments' as check_name, COUNT(*) as count
-- FROM firm_location_assignments fla
-- JOIN locations_enhanced le ON fla.location_id = le.id
-- WHERE fla.rooms_used > le.total_rooms;

-- Check for missing revenue data
-- SELECT 'Entities without revenue' as check_name, COUNT(*) as count
-- FROM business_entities be
-- LEFT JOIN revenue_entries_enhanced re ON be.id = re.business_entity_id
-- WHERE re.id IS NULL AND be.active = 1;

PRAGMA foreign_keys = ON;

-- Migration completed successfully
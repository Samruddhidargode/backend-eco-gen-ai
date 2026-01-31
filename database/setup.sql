-- ========================================
-- Carbon Platform Database Setup
-- PostgreSQL 18.1 + TimescaleDB Extension
-- ========================================

-- Enable TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ========================================
-- RELATIONAL TABLES (Postgres)
-- ========================================

-- Organizations (Allianz business units)
CREATE TABLE IF NOT EXISTS organizations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    region VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Projects (AI workloads/applications)
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    business_unit VARCHAR(255),
    zone VARCHAR(10) DEFAULT 'DE', -- ElectricityMap zone
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- API Keys for authentication
CREATE TABLE IF NOT EXISTS api_keys (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    key_hash VARCHAR(255) NOT NULL UNIQUE,
    key_prefix VARCHAR(20) NOT NULL, -- For display (sk_live_xxx)
    name VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_used_at TIMESTAMPTZ
);

-- Runs (execution sessions)
CREATE TABLE IF NOT EXISTS runs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    host_id UUID, -- Machine identifier
    name VARCHAR(255),
    status VARCHAR(50) DEFAULT 'running', -- running, completed, failed
    started_at TIMESTAMPTZ DEFAULT NOW(),
    ended_at TIMESTAMPTZ,
    metadata JSONB, -- Flexible metadata storage
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Computed emissions (aggregated results)
CREATE TABLE IF NOT EXISTS emissions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    run_id UUID REFERENCES runs(id) ON DELETE CASCADE,
    
    -- Energy breakdown (kWh)
    energy_cpu_kwh FLOAT DEFAULT 0,
    energy_gpu_kwh FLOAT DEFAULT 0,
    energy_ram_kwh FLOAT DEFAULT 0,
    energy_total_kwh FLOAT DEFAULT 0,
    
    -- Emissions breakdown (gCO2)
    emissions_cpu_g FLOAT DEFAULT 0,
    emissions_gpu_g FLOAT DEFAULT 0,
    emissions_ram_g FLOAT DEFAULT 0,
    emissions_total_g FLOAT DEFAULT 0,
    
    -- Carbon intensity used
    carbon_intensity_g_per_kwh FLOAT,
    carbon_source VARCHAR(100), -- 'electricitymap', 'static', 'estimated'
    zone VARCHAR(10),
    
    -- Confidence metrics
    confidence_score FLOAT, -- 0.0 to 1.0
    confidence_cpu FLOAT,
    confidence_gpu FLOAT,
    confidence_ram FLOAT,
    
    -- Metadata
    model_version VARCHAR(50) DEFAULT 'v1.0',
    computation_method VARCHAR(100),
    computed_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(run_id) -- One emission record per run
);

-- Calibration profiles (hardware-specific correction factors)
CREATE TABLE IF NOT EXISTS calibration_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    hardware_signature VARCHAR(255) NOT NULL UNIQUE, -- CPU+GPU model hash
    
    -- CPU calibration
    cpu_model VARCHAR(255),
    cpu_alpha FLOAT DEFAULT 1.0, -- Correction: measured = alpha * estimated + beta
    cpu_beta FLOAT DEFAULT 0.0,
    cpu_confidence FLOAT DEFAULT 0.7,
    
    -- GPU calibration
    gpu_model VARCHAR(255),
    gpu_alpha FLOAT DEFAULT 1.0,
    gpu_beta FLOAT DEFAULT 0.0,
    gpu_confidence FLOAT DEFAULT 0.8,
    
    -- Validation metadata
    sample_count INTEGER DEFAULT 0,
    last_validated_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ========================================
-- TIME-SERIES TABLE (TimescaleDB)
-- ========================================

-- Raw telemetry metrics from SDK
CREATE TABLE IF NOT EXISTS raw_metrics (
    timestamp TIMESTAMPTZ NOT NULL,
    run_id UUID NOT NULL,
    
    -- CPU metrics
    cpu_power_w FLOAT,
    cpu_utilization FLOAT,
    cpu_method VARCHAR(50), -- 'rapl', 'tdp', 'heuristic'
    
    -- GPU metrics
    gpu_power_w FLOAT,
    gpu_utilization FLOAT,
    gpu_method VARCHAR(50), -- 'nvml', 'heuristic'
    gpu_memory_used_mb FLOAT,
    
    -- RAM metrics
    ram_power_w FLOAT,
    ram_memory_gb FLOAT,
    
    -- System metrics
    host_id UUID,
    
    -- Metadata
    sdk_version VARCHAR(50),
    ingested_at TIMESTAMPTZ DEFAULT NOW()
);

-- Convert to TimescaleDB hypertable (time-series optimized)
SELECT create_hypertable('raw_metrics', 'timestamp', 
    if_not_exists => TRUE,
    chunk_time_interval => INTERVAL '1 day'
);

-- Create index on run_id for fast queries
CREATE INDEX IF NOT EXISTS idx_raw_metrics_run_id ON raw_metrics(run_id, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_raw_metrics_host_id ON raw_metrics(host_id, timestamp DESC);

-- ========================================
-- STATIC CARBON INTENSITY DATA
-- (Fallback when ElectricityMap is unavailable)
-- ========================================

CREATE TABLE IF NOT EXISTS carbon_intensity_static (
    zone VARCHAR(10) PRIMARY KEY,
    country_name VARCHAR(100),
    avg_carbon_intensity_g_per_kwh FLOAT NOT NULL,
    renewable_percentage FLOAT,
    data_source VARCHAR(255),
    last_updated TIMESTAMPTZ DEFAULT NOW()
);

-- Insert Allianz key market data (2025 averages)
INSERT INTO carbon_intensity_static (zone, country_name, avg_carbon_intensity_g_per_kwh, renewable_percentage) VALUES
    ('IN', 'India', 630, 22.0),
    ('DE', 'Germany', 420, 46.2),
    ('FR', 'France', 85, 70.6),
    ('IT', 'Italy', 380, 43.1),
    ('GB', 'United Kingdom', 250, 42.8),
    ('US', 'United States', 400, 21.5),
    ('CN', 'China', 555, 28.8),
    ('JP', 'Japan', 480, 22.4),
    ('AU', 'Australia', 620, 32.5),
    ('CH', 'Switzerland', 45, 76.2),
    ('AT', 'Austria', 150, 78.2),
    ('BE', 'Belgium', 180, 48.3),
    ('NL', 'Netherlands', 380, 38.6),
    ('ES', 'Spain', 220, 47.4)
ON CONFLICT (zone) DO NOTHING;

-- ========================================
-- VIEWS FOR COMMON QUERIES
-- ========================================

-- Project emissions summary
CREATE OR REPLACE VIEW project_emissions_summary AS
SELECT 
    p.id AS project_id,
    p.name AS project_name,
    p.business_unit,
    COUNT(DISTINCT r.id) AS total_runs,
    SUM(e.energy_total_kwh) AS total_energy_kwh,
    SUM(e.emissions_total_g) AS total_emissions_g,
    AVG(e.confidence_score) AS avg_confidence,
    MAX(r.ended_at) AS last_run_at
FROM projects p
LEFT JOIN runs r ON p.id = r.project_id
LEFT JOIN emissions e ON r.id = e.run_id
GROUP BY p.id, p.name, p.business_unit;

-- Recent runs with emissions
CREATE OR REPLACE VIEW recent_runs_with_emissions AS
SELECT 
    r.id AS run_id,
    r.name AS run_name,
    p.name AS project_name,
    r.started_at,
    r.ended_at,
    r.status,
    e.energy_total_kwh,
    e.emissions_total_g,
    e.confidence_score,
    e.zone
FROM runs r
JOIN projects p ON r.project_id = p.id
LEFT JOIN emissions e ON r.id = e.run_id
ORDER BY r.started_at DESC
LIMIT 100;

-- ========================================
-- INDEXES FOR PERFORMANCE
-- ========================================

CREATE INDEX IF NOT EXISTS idx_projects_org_id ON projects(organization_id);
CREATE INDEX IF NOT EXISTS idx_runs_project_id ON runs(project_id, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_runs_status ON runs(status);
CREATE INDEX IF NOT EXISTS idx_emissions_run_id ON emissions(run_id);
CREATE INDEX IF NOT EXISTS idx_api_keys_project_id ON api_keys(project_id);
CREATE INDEX IF NOT EXISTS idx_api_keys_hash ON api_keys(key_hash);

-- ========================================
-- SAMPLE DATA (for testing)
-- ========================================

-- Sample organization
INSERT INTO organizations (id, name, region) VALUES
    ('550e8400-e29b-41d4-a716-446655440000', 'Allianz Technology', 'Global')
ON CONFLICT DO NOTHING;

-- Sample project
INSERT INTO projects (id, organization_id, name, description, business_unit, zone) VALUES
    ('550e8400-e29b-41d4-a716-446655440001', 
     '550e8400-e29b-41d4-a716-446655440000',
     'Claims Processing AI',
     'Automated insurance claims processing using LLM',
     'Claims & Underwriting',
     'DE')
ON CONFLICT DO NOTHING;

-- Sample API key (hash of 'test_key_12345')
INSERT INTO api_keys (project_id, key_hash, key_prefix, name) VALUES
    ('550e8400-e29b-41d4-a716-446655440001',
     '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5NU7K8qW8qkLm',
     'sk_test_123',
     'Development Key')
ON CONFLICT DO NOTHING;

-- ========================================
-- COMPLETED
-- ========================================

SELECT 'Database setup completed successfully!' AS status;

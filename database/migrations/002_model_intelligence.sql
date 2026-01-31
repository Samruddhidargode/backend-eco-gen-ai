-- Model Intelligence & Advanced Features
-- Add tables for model benchmarks, limits, alerts, and recommendations

-- ============================================
-- MODEL BENCHMARKS
-- ============================================
CREATE TABLE IF NOT EXISTS model_benchmarks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_name VARCHAR(255) NOT NULL UNIQUE,
    provider VARCHAR(100) NOT NULL, -- openai, anthropic, meta, google, etc.
    model_family VARCHAR(100), -- gpt-4, claude, llama, gemini
    avg_power_watts DECIMAL(10, 2) NOT NULL, -- Average power consumption
    efficiency_score DECIMAL(3, 2) NOT NULL CHECK (efficiency_score BETWEEN 0 AND 1), -- 0-1 score
    cost_per_1k_tokens DECIMAL(10, 4), -- USD per 1000 tokens
    tokens_per_second DECIMAL(10, 2), -- Throughput
    memory_gb DECIMAL(10, 2), -- Memory requirements
    is_active BOOLEAN DEFAULT true,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Index for fast lookups
CREATE INDEX idx_model_benchmarks_name ON model_benchmarks(model_name);
CREATE INDEX idx_model_benchmarks_provider ON model_benchmarks(provider);
CREATE INDEX idx_model_benchmarks_efficiency ON model_benchmarks(efficiency_score DESC);

-- Sample model data
INSERT INTO model_benchmarks (model_name, provider, model_family, avg_power_watts, efficiency_score, cost_per_1k_tokens, tokens_per_second, memory_gb, metadata) VALUES
    ('gpt-4', 'openai', 'gpt-4', 350.0, 0.70, 0.06, 25.0, 80.0, '{"context_length": 8192, "released": "2023-03"}'),
    ('gpt-4-turbo', 'openai', 'gpt-4', 320.0, 0.75, 0.03, 35.0, 70.0, '{"context_length": 128000, "released": "2023-11"}'),
    ('gpt-3.5-turbo', 'openai', 'gpt-3.5', 180.0, 0.85, 0.002, 50.0, 40.0, '{"context_length": 16384, "released": "2022-11"}'),
    ('claude-3-opus', 'anthropic', 'claude-3', 300.0, 0.72, 0.075, 28.0, 75.0, '{"context_length": 200000, "released": "2024-03"}'),
    ('claude-3-sonnet', 'anthropic', 'claude-3', 200.0, 0.82, 0.015, 40.0, 50.0, '{"context_length": 200000, "released": "2024-03"}'),
    ('claude-3-haiku', 'anthropic', 'claude-3', 120.0, 0.90, 0.0008, 60.0, 30.0, '{"context_length": 200000, "released": "2024-03"}'),
    ('llama-3-70b', 'meta', 'llama-3', 180.0, 0.88, 0.001, 45.0, 140.0, '{"context_length": 8192, "released": "2024-04", "open_source": true}'),
    ('llama-3-8b', 'meta', 'llama-3', 80.0, 0.92, 0.0002, 80.0, 16.0, '{"context_length": 8192, "released": "2024-04", "open_source": true}'),
    ('gemini-pro', 'google', 'gemini', 250.0, 0.78, 0.00125, 42.0, 60.0, '{"context_length": 32768, "released": "2023-12"}'),
    ('gemini-flash', 'google', 'gemini', 150.0, 0.86, 0.000125, 65.0, 35.0, '{"context_length": 32768, "released": "2024-05"}'),
    ('mistral-large', 'mistral', 'mistral', 220.0, 0.80, 0.012, 38.0, 55.0, '{"context_length": 32768, "released": "2024-02"}'),
    ('mistral-medium', 'mistral', 'mistral', 160.0, 0.84, 0.0027, 48.0, 42.0, '{"context_length": 32768, "released": "2023-12"}')
ON CONFLICT (model_name) DO NOTHING;


-- ============================================
-- PROJECT LIMITS & BUDGETS
-- ============================================
CREATE TABLE IF NOT EXISTS project_limits (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    limit_type VARCHAR(50) NOT NULL, -- daily, weekly, monthly, total
    
    -- Emissions limits
    max_emissions_kg DECIMAL(10, 3), -- Maximum CO2 in kg
    current_emissions_kg DECIMAL(10, 3) DEFAULT 0,
    
    -- Energy limits
    max_energy_kwh DECIMAL(10, 3), -- Maximum energy in kWh
    current_energy_kwh DECIMAL(10, 3) DEFAULT 0,
    
    -- Cost limits
    max_cost_usd DECIMAL(10, 2), -- Maximum cost
    current_cost_usd DECIMAL(10, 2) DEFAULT 0,
    
    -- Run count limits
    max_runs INTEGER, -- Maximum number of runs
    current_runs INTEGER DEFAULT 0,
    
    -- Alert thresholds (percentage)
    alert_threshold_1 INTEGER DEFAULT 70, -- First warning at 70%
    alert_threshold_2 INTEGER DEFAULT 90, -- Second warning at 90%
    alert_threshold_3 INTEGER DEFAULT 100, -- Critical at 100%
    
    -- Alert status
    last_alert_sent TIMESTAMP WITH TIME ZONE,
    alert_count INTEGER DEFAULT 0,
    is_limit_reached BOOLEAN DEFAULT false,
    
    -- Period tracking
    period_start TIMESTAMP WITH TIME ZONE NOT NULL,
    period_end TIMESTAMP WITH TIME ZONE NOT NULL,
    
    -- Actions when limit reached
    stop_runs_on_limit BOOLEAN DEFAULT false, -- Block new runs
    send_email_alerts BOOLEAN DEFAULT true,
    send_webhook_alerts BOOLEAN DEFAULT false,
    webhook_url TEXT,
    
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(project_id, limit_type, period_start)
);

CREATE INDEX idx_project_limits_project ON project_limits(project_id);
CREATE INDEX idx_project_limits_active ON project_limits(is_active) WHERE is_active = true;
CREATE INDEX idx_project_limits_reached ON project_limits(is_limit_reached) WHERE is_limit_reached = true;


-- ============================================
-- ALERTS & NOTIFICATIONS
-- ============================================
CREATE TABLE IF NOT EXISTS alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    run_id UUID REFERENCES runs(id) ON DELETE CASCADE,
    
    alert_type VARCHAR(50) NOT NULL, -- limit_warning, limit_reached, high_emissions, recommendation, anomaly
    severity VARCHAR(20) NOT NULL, -- info, warning, critical
    
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    
    -- Alert data
    current_value DECIMAL(10, 3),
    threshold_value DECIMAL(10, 3),
    percentage DECIMAL(5, 2), -- Percentage of limit used
    
    -- Recommended actions
    recommendations JSONB,
    
    -- Notification status
    is_read BOOLEAN DEFAULT false,
    is_acknowledged BOOLEAN DEFAULT false,
    acknowledged_by UUID REFERENCES users(id),
    acknowledged_at TIMESTAMP WITH TIME ZONE,
    
    -- Delivery status
    email_sent BOOLEAN DEFAULT false,
    email_sent_at TIMESTAMP WITH TIME ZONE,
    webhook_sent BOOLEAN DEFAULT false,
    webhook_sent_at TIMESTAMP WITH TIME ZONE,
    
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_alerts_org ON alerts(organization_id);
CREATE INDEX idx_alerts_project ON alerts(project_id);
CREATE INDEX idx_alerts_type ON alerts(alert_type);
CREATE INDEX idx_alerts_unread ON alerts(is_read) WHERE is_read = false;
CREATE INDEX idx_alerts_created ON alerts(created_at DESC);


-- ============================================
-- RECOMMENDATIONS CACHE
-- ============================================
CREATE TABLE IF NOT EXISTS recommendations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id UUID NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    
    -- Current run details
    current_model VARCHAR(255),
    current_region VARCHAR(10),
    current_emissions_g DECIMAL(10, 3),
    current_cost_usd DECIMAL(10, 4),
    
    -- Recommendations array
    model_recommendations JSONB NOT NULL, -- Array of alternative models
    region_recommendations JSONB NOT NULL, -- Array of alternative regions
    combined_recommendations JSONB NOT NULL, -- Best combinations
    
    -- Potential savings
    best_emissions_saving_g DECIMAL(10, 3),
    best_emissions_saving_pct DECIMAL(5, 2),
    best_cost_saving_usd DECIMAL(10, 4),
    best_cost_saving_pct DECIMAL(5, 2),
    
    -- Annual projections
    annual_emissions_kg DECIMAL(10, 2),
    annual_savings_kg DECIMAL(10, 2),
    annual_cost_usd DECIMAL(10, 2),
    annual_savings_usd DECIMAL(10, 2),
    trees_equivalent DECIMAL(10, 2),
    
    confidence_score DECIMAL(3, 2) CHECK (confidence_score BETWEEN 0 AND 1),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP + INTERVAL '7 days')
);

CREATE INDEX idx_recommendations_run ON recommendations(run_id);
CREATE INDEX idx_recommendations_project ON recommendations(project_id);
CREATE INDEX idx_recommendations_created ON recommendations(created_at DESC);


-- ============================================
-- USER PREFERENCES & SETTINGS
-- ============================================
CREATE TABLE IF NOT EXISTS user_preferences (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    
    -- Notification preferences
    email_daily_summary BOOLEAN DEFAULT true,
    email_weekly_report BOOLEAN DEFAULT true,
    email_limit_alerts BOOLEAN DEFAULT true,
    email_recommendations BOOLEAN DEFAULT false,
    
    -- Dashboard preferences
    default_time_range VARCHAR(20) DEFAULT '7d', -- 1d, 7d, 30d, 90d
    default_chart_type VARCHAR(20) DEFAULT 'line', -- line, bar, area
    show_recommendations BOOLEAN DEFAULT true,
    show_cost BOOLEAN DEFAULT true,
    
    -- Threshold preferences
    high_emissions_threshold_g DECIMAL(10, 2) DEFAULT 10.0,
    anomaly_detection_enabled BOOLEAN DEFAULT true,
    
    -- Preferred models/regions
    preferred_models TEXT[], -- Array of preferred model names
    preferred_regions TEXT[], -- Array of preferred region codes
    
    timezone VARCHAR(50) DEFAULT 'UTC',
    locale VARCHAR(10) DEFAULT 'en-US',
    
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);


-- ============================================
-- TEAM COLLABORATION
-- ============================================
CREATE TABLE IF NOT EXISTS project_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    role VARCHAR(50) NOT NULL, -- owner, admin, developer, viewer
    
    -- Permissions
    can_create_runs BOOLEAN DEFAULT true,
    can_view_api_keys BOOLEAN DEFAULT false,
    can_manage_limits BOOLEAN DEFAULT false,
    can_invite_members BOOLEAN DEFAULT false,
    
    invited_by UUID REFERENCES users(id),
    invited_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    joined_at TIMESTAMP WITH TIME ZONE,
    
    is_active BOOLEAN DEFAULT true,
    
    UNIQUE(project_id, user_id)
);

CREATE INDEX idx_project_members_project ON project_members(project_id);
CREATE INDEX idx_project_members_user ON project_members(user_id);


-- ============================================
-- AUDIT LOG (for compliance & debugging)
-- ============================================
CREATE TABLE IF NOT EXISTS audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    
    action VARCHAR(100) NOT NULL, -- login, create_project, delete_run, update_limit, etc.
    resource_type VARCHAR(50), -- project, run, api_key, limit
    resource_id UUID,
    
    -- Details
    old_value JSONB,
    new_value JSONB,
    ip_address INET,
    user_agent TEXT,
    
    status VARCHAR(20) DEFAULT 'success', -- success, failure
    error_message TEXT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_log_org ON audit_log(organization_id);
CREATE INDEX idx_audit_log_user ON audit_log(user_id);
CREATE INDEX idx_audit_log_created ON audit_log(created_at DESC);
CREATE INDEX idx_audit_log_action ON audit_log(action);


-- ============================================
-- MATERIALIZED VIEW: Project Summary (for fast dashboards)
-- ============================================
CREATE MATERIALIZED VIEW IF NOT EXISTS project_summary AS
SELECT 
    p.id as project_id,
    p.name as project_name,
    p.organization_id,
    COUNT(DISTINCT r.id) as total_runs,
    SUM(e.emissions_total_g) / 1000.0 as total_emissions_kg,
    SUM(e.energy_total_kwh) as total_energy_kwh,
    AVG(e.confidence_score) as avg_confidence,
    MAX(r.ended_at) as last_run_at,
    COUNT(DISTINCT CASE WHEN r.status = 'running' THEN r.id END) as active_runs,
    CURRENT_TIMESTAMP as refreshed_at
FROM projects p
LEFT JOIN runs r ON r.project_id = p.id
LEFT JOIN emissions e ON e.run_id = r.id
GROUP BY p.id, p.name, p.organization_id;

CREATE UNIQUE INDEX idx_project_summary_project ON project_summary(project_id);

-- Function to refresh the materialized view
CREATE OR REPLACE FUNCTION refresh_project_summary()
RETURNS TRIGGER AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY project_summary;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Trigger to auto-refresh (throttled to avoid too frequent refreshes)
-- Note: In production, refresh this periodically via cron job instead


-- ============================================
-- SAMPLE DATA: Set up default limits for test project
-- ============================================
INSERT INTO project_limits (project_id, limit_type, max_emissions_kg, max_energy_kwh, max_cost_usd, max_runs, period_start, period_end, stop_runs_on_limit)
VALUES 
    ('550e8400-e29b-41d4-a716-446655440001', 'monthly', 100.0, 500.0, 1000.0, 10000, 
     DATE_TRUNC('month', CURRENT_TIMESTAMP), 
     DATE_TRUNC('month', CURRENT_TIMESTAMP) + INTERVAL '1 month',
     false)
ON CONFLICT DO NOTHING;

-- Add default user preferences for test user
INSERT INTO user_preferences (user_id, email_daily_summary, email_weekly_report, email_limit_alerts)
VALUES ('550e8400-e29b-41d4-a716-446655440000', true, true, true)
ON CONFLICT DO NOTHING;

COMMIT;

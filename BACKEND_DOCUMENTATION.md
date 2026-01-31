# ECO GEN AI - Carbon Platform Backend Documentation

> **Last Updated:** January 31, 2026  
> **Version:** 1.0.0  
> **Database:** PostgreSQL  
> **Framework:** FastAPI + SQLAlchemy

---

## 📋 Table of Contents

1. [Configuration](#configuration)
2. [Database Connection](#database-connection)
3. [PostgreSQL Tables & Fields](#postgresql-tables--fields)
4. [API Endpoints](#api-endpoints)
5. [Authentication](#authentication)
6. [Test Credentials](#test-credentials)
7. [Seed Data Summary](#seed-data-summary)

---

## ⚙️ Configuration

### Environment Variables (`.env`)

```env
# Database
DATABASE_URL=postgresql://postgres:root@127.0.0.1:5432/carbon_platform
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# API
API_HOST=0.0.0.0
API_PORT=8000
API_RELOAD=true
API_WORKERS=4

# Authentication
SECRET_KEY=dev-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Frontend
FRONTEND_URL=http://localhost:3000

# OAuth (Optional)
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=

# ElectricityMap API
ELECTRICITYMAP_API_URL=https://api.electricitymaps.com/v3
ELECTRICITYMAP_API_KEY=

# Carbon Intensity Cache
CARBON_CACHE_TTL_HOURS=24

# Redis (Optional)
REDIS_URL=redis://localhost:6379/0

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/carbon-platform.log

# CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:3001

# Default Zones (Allianz Global)
DEFAULT_ZONES=IN,DE,FR,IT,GB,US,CN,JP,AU,CH,AT,BE,NL,ES
```

---

## 🗄️ Database Connection

**PostgreSQL Connection String:**
```
postgresql://postgres:root@127.0.0.1:5432/carbon_platform
```

**Connection Pool:**
- Pool Size: 20
- Max Overflow: 10
- Pool Pre-Ping: Enabled

---

## 📊 PostgreSQL Tables & Fields

### 1. `organizations`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid4 | Unique identifier |
| `name` | VARCHAR(255) | NOT NULL | Organization name |
| `region` | VARCHAR(100) | - | Geographic region |
| `created_at` | TIMESTAMP WITH TZ | DEFAULT now() | Creation timestamp |
| `updated_at` | TIMESTAMP WITH TZ | DEFAULT now(), ON UPDATE | Last update timestamp |

**Relationships:**
- Has many `projects`
- Has many `users`

---

### 2. `users`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid4 | Unique identifier |
| `email` | VARCHAR(255) | UNIQUE, NOT NULL, INDEX | User email |
| `password_hash` | VARCHAR(255) | NOT NULL | Bcrypt hashed password |
| `full_name` | VARCHAR(255) | - | Display name |
| `organization_id` | UUID | FK → organizations.id (CASCADE) | User's organization |
| `is_active` | BOOLEAN | DEFAULT true | Account active status |
| `is_verified` | BOOLEAN | DEFAULT false | Email verified |
| `email_verified_at` | TIMESTAMP WITH TZ | - | Verification timestamp |
| `last_login_at` | TIMESTAMP WITH TZ | - | Last login timestamp |
| `created_at` | TIMESTAMP WITH TZ | DEFAULT now() | Creation timestamp |
| `updated_at` | TIMESTAMP WITH TZ | DEFAULT now(), ON UPDATE | Last update timestamp |

**Relationships:**
- Belongs to `organization`
- Has one `user_preferences`
- Has many `project_memberships`

---

### 3. `projects`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid4 | Unique identifier |
| `organization_id` | UUID | FK → organizations.id (CASCADE) | Parent organization |
| `name` | VARCHAR(255) | NOT NULL | Project name |
| `description` | TEXT | - | Project description |
| `business_unit` | VARCHAR(255) | - | Business unit name |
| `zone` | VARCHAR(10) | DEFAULT 'DE' | ElectricityMap zone code |
| `created_at` | TIMESTAMP WITH TZ | DEFAULT now() | Creation timestamp |
| `updated_at` | TIMESTAMP WITH TZ | DEFAULT now(), ON UPDATE | Last update timestamp |

**Relationships:**
- Belongs to `organization`
- Has many `api_keys`
- Has many `runs`
- Has many `project_limits`

---

### 4. `api_keys`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid4 | Unique identifier |
| `project_id` | UUID | FK → projects.id (CASCADE) | Parent project |
| `key_hash` | VARCHAR(255) | NOT NULL, UNIQUE | SHA256 hash of key |
| `key_prefix` | VARCHAR(20) | NOT NULL | First 15 chars (e.g., "sk_live_abc...") |
| `name` | VARCHAR(255) | - | Friendly name |
| `is_active` | BOOLEAN | DEFAULT true | Key active status |
| `created_at` | TIMESTAMP WITH TZ | DEFAULT now() | Creation timestamp |
| `last_used_at` | TIMESTAMP WITH TZ | - | Last usage timestamp |

**Relationships:**
- Belongs to `project`

---

### 5. `runs`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid4 | Unique identifier |
| `project_id` | UUID | FK → projects.id (CASCADE) | Parent project |
| `host_id` | UUID | - | Machine identifier |
| `name` | VARCHAR(255) | - | Run name/description |
| `status` | VARCHAR(50) | DEFAULT 'running' | Status: running, completed, failed |
| `started_at` | TIMESTAMP WITH TZ | DEFAULT now() | Start timestamp |
| `ended_at` | TIMESTAMP WITH TZ | - | End timestamp |
| `metadata` | JSONB | - | Flexible metadata (model_name, tokens, etc.) |
| `created_at` | TIMESTAMP WITH TZ | DEFAULT now() | Creation timestamp |

**JSONB metadata structure:**
```json
{
  "model_name": "GPT-4",
  "provider": "openai",
  "input_tokens": 1500,
  "output_tokens": 500,
  "region": "us-east-1",
  "request_type": "completion",
  "duration_seconds": 2.5,
  "zone": "DE"
}
```

**Relationships:**
- Belongs to `project`
- Has one `emission`

---

### 6. `emissions`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid4 | Unique identifier |
| `run_id` | UUID | FK → runs.id (CASCADE), UNIQUE | Parent run (1:1) |
| `energy_cpu_kwh` | FLOAT | DEFAULT 0.0 | CPU energy consumption |
| `energy_gpu_kwh` | FLOAT | DEFAULT 0.0 | GPU energy consumption |
| `energy_ram_kwh` | FLOAT | DEFAULT 0.0 | RAM energy consumption |
| `energy_total_kwh` | FLOAT | DEFAULT 0.0 | Total energy consumption |
| `emissions_cpu_g` | FLOAT | DEFAULT 0.0 | CPU CO₂ emissions (grams) |
| `emissions_gpu_g` | FLOAT | DEFAULT 0.0 | GPU CO₂ emissions (grams) |
| `emissions_ram_g` | FLOAT | DEFAULT 0.0 | RAM CO₂ emissions (grams) |
| `emissions_total_g` | FLOAT | DEFAULT 0.0 | Total CO₂ emissions (grams) |
| `carbon_intensity_g_per_kwh` | FLOAT | - | Carbon intensity used |
| `carbon_source` | VARCHAR(100) | - | Source: electricitymap, static, estimated |
| `zone` | VARCHAR(10) | - | ElectricityMap zone code |
| `confidence_score` | FLOAT | - | Overall confidence (0.0-1.0) |
| `confidence_cpu` | FLOAT | - | CPU confidence |
| `confidence_gpu` | FLOAT | - | GPU confidence |
| `confidence_ram` | FLOAT | - | RAM confidence |
| `model_version` | VARCHAR(50) | DEFAULT 'v1.0' | Emissions model version |
| `computation_method` | VARCHAR(100) | - | Method used |
| `computed_at` | TIMESTAMP WITH TZ | DEFAULT now() | Computation timestamp |

**Relationships:**
- Belongs to `run` (1:1)

---

### 7. `model_benchmarks`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid4 | Unique identifier |
| `model_name` | VARCHAR(255) | UNIQUE, NOT NULL, INDEX | Model name (e.g., "GPT-4") |
| `provider` | VARCHAR(100) | NOT NULL, INDEX | Provider (OpenAI, Anthropic, etc.) |
| `model_family` | VARCHAR(100) | - | Family (GPT, Claude, Llama, etc.) |
| `avg_power_watts` | DECIMAL(10,2) | NOT NULL | Average power consumption |
| `efficiency_score` | DECIMAL(3,2) | NOT NULL, CHECK 0-1 | Efficiency rating (0-1) |
| `cost_per_1k_tokens` | DECIMAL(10,4) | - | Cost per 1000 tokens (USD) |
| `tokens_per_second` | DECIMAL(10,2) | - | Processing speed |
| `memory_gb` | DECIMAL(10,2) | - | Memory requirement |
| `is_active` | BOOLEAN | DEFAULT true | Active status |
| `metadata` | JSONB | - | Additional metadata |
| `created_at` | TIMESTAMP WITH TZ | DEFAULT now() | Creation timestamp |
| `updated_at` | TIMESTAMP WITH TZ | DEFAULT now(), ON UPDATE | Last update timestamp |

---

### 8. `project_limits`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid4 | Unique identifier |
| `project_id` | UUID | FK → projects.id (CASCADE), NOT NULL | Parent project |
| `limit_type` | VARCHAR(50) | NOT NULL | Type: daily, weekly, monthly, total |
| `max_emissions_kg` | DECIMAL(10,3) | - | Maximum emissions allowed |
| `current_emissions_kg` | DECIMAL(10,3) | DEFAULT 0 | Current emissions used |
| `max_energy_kwh` | DECIMAL(10,3) | - | Maximum energy allowed |
| `current_energy_kwh` | DECIMAL(10,3) | DEFAULT 0 | Current energy used |
| `max_cost_usd` | DECIMAL(10,2) | - | Maximum cost allowed |
| `current_cost_usd` | DECIMAL(10,2) | DEFAULT 0 | Current cost used |
| `max_runs` | INTEGER | - | Maximum runs allowed |
| `current_runs` | INTEGER | DEFAULT 0 | Current run count |
| `alert_threshold_1` | INTEGER | DEFAULT 70 | First alert threshold (%) |
| `alert_threshold_2` | INTEGER | DEFAULT 90 | Second alert threshold (%) |
| `alert_threshold_3` | INTEGER | DEFAULT 100 | Critical threshold (%) |
| `last_alert_sent` | TIMESTAMP WITH TZ | - | Last alert timestamp |
| `alert_count` | INTEGER | DEFAULT 0 | Total alerts sent |
| `is_limit_reached` | BOOLEAN | DEFAULT false | Limit reached flag |
| `period_start` | TIMESTAMP WITH TZ | NOT NULL | Period start date |
| `period_end` | TIMESTAMP WITH TZ | NOT NULL | Period end date |
| `stop_runs_on_limit` | BOOLEAN | DEFAULT false | Block runs when limit reached |
| `send_email_alerts` | BOOLEAN | DEFAULT true | Send email notifications |
| `send_webhook_alerts` | BOOLEAN | DEFAULT false | Send webhook notifications |
| `webhook_url` | TEXT | - | Webhook URL |
| `is_active` | BOOLEAN | DEFAULT true | Active status |
| `created_at` | TIMESTAMP WITH TZ | DEFAULT now() | Creation timestamp |
| `updated_at` | TIMESTAMP WITH TZ | DEFAULT now(), ON UPDATE | Last update timestamp |

**Unique Constraint:** `(project_id, limit_type, period_start)`

---

### 9. `alerts`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid4 | Unique identifier |
| `organization_id` | UUID | FK → organizations.id (CASCADE), NOT NULL | Organization |
| `project_id` | UUID | FK → projects.id (CASCADE) | Project (optional) |
| `run_id` | UUID | FK → runs.id (CASCADE) | Run (optional) |
| `alert_type` | VARCHAR(50) | NOT NULL | Type: limit_warning, limit_reached, high_emissions, etc. |
| `severity` | VARCHAR(20) | NOT NULL | Severity: info, warning, critical |
| `title` | VARCHAR(255) | NOT NULL | Alert title |
| `message` | TEXT | NOT NULL | Alert message |
| `current_value` | DECIMAL(10,3) | - | Current metric value |
| `threshold_value` | DECIMAL(10,3) | - | Threshold that triggered alert |
| `percentage` | DECIMAL(5,2) | - | Percentage of limit used |
| `recommendations` | JSONB | - | Suggested actions |
| `is_read` | BOOLEAN | DEFAULT false | Read status |
| `is_acknowledged` | BOOLEAN | DEFAULT false | Acknowledged status |
| `acknowledged_by` | UUID | FK → users.id | User who acknowledged |
| `acknowledged_at` | TIMESTAMP WITH TZ | - | Acknowledgement timestamp |
| `email_sent` | BOOLEAN | DEFAULT false | Email notification sent |
| `email_sent_at` | TIMESTAMP WITH TZ | - | Email sent timestamp |
| `webhook_sent` | BOOLEAN | DEFAULT false | Webhook notification sent |
| `webhook_sent_at` | TIMESTAMP WITH TZ | - | Webhook sent timestamp |
| `metadata` | JSONB | - | Additional metadata |
| `created_at` | TIMESTAMP WITH TZ | DEFAULT now(), INDEX | Creation timestamp |
| `expires_at` | TIMESTAMP WITH TZ | - | Expiration timestamp |

---

### 10. `recommendations`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid4 | Unique identifier |
| `run_id` | UUID | FK → runs.id (CASCADE), NOT NULL | Parent run |
| `project_id` | UUID | FK → projects.id (CASCADE), NOT NULL | Parent project |
| `current_model` | VARCHAR(255) | - | Current AI model used |
| `current_region` | VARCHAR(10) | - | Current region/zone |
| `current_emissions_g` | DECIMAL(10,3) | - | Current emissions |
| `current_cost_usd` | DECIMAL(10,4) | - | Current cost |
| `model_recommendations` | JSONB | NOT NULL | Model alternatives |
| `region_recommendations` | JSONB | NOT NULL | Region alternatives |
| `combined_recommendations` | JSONB | NOT NULL | Combined optimizations |
| `best_emissions_saving_g` | DECIMAL(10,3) | - | Best potential savings (g) |
| `best_emissions_saving_pct` | DECIMAL(5,2) | - | Best savings percentage |
| `best_cost_saving_usd` | DECIMAL(10,4) | - | Best cost savings |
| `best_cost_saving_pct` | DECIMAL(5,2) | - | Best cost savings % |
| `annual_emissions_kg` | DECIMAL(10,2) | - | Projected annual emissions |
| `annual_savings_kg` | DECIMAL(10,2) | - | Projected annual savings |
| `annual_cost_usd` | DECIMAL(10,2) | - | Projected annual cost |
| `annual_savings_usd` | DECIMAL(10,2) | - | Projected annual savings |
| `trees_equivalent` | DECIMAL(10,2) | - | Trees needed to offset |
| `confidence_score` | DECIMAL(3,2) | CHECK 0-1 | Recommendation confidence |
| `created_at` | TIMESTAMP WITH TZ | DEFAULT now(), INDEX | Creation timestamp |
| `expires_at` | TIMESTAMP WITH TZ | - | Expiration timestamp |

**JSONB recommendation structure:**
```json
{
  "model_recommendations": [
    {
      "model": "Claude-3-Haiku",
      "emissions_reduction_pct": 65,
      "estimated_emissions_g": 1.2,
      "reason": "Lower energy consumption with similar accuracy"
    }
  ],
  "region_recommendations": [
    {
      "region": "CH",
      "carbon_intensity": 30,
      "emissions_reduction_pct": 45,
      "reason": "Swiss hydro power - very low carbon intensity"
    }
  ],
  "combined_recommendations": [
    {
      "model": "Claude-3-Haiku",
      "region": "CH",
      "combined_reduction_pct": 80,
      "reason": "Best combination of efficient model and green region"
    }
  ]
}
```

---

### 11. `user_preferences`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `user_id` | UUID | PRIMARY KEY, FK → users.id (CASCADE) | User ID |
| `email_daily_summary` | BOOLEAN | DEFAULT true | Daily email summary |
| `email_weekly_report` | BOOLEAN | DEFAULT true | Weekly email report |
| `email_limit_alerts` | BOOLEAN | DEFAULT true | Limit alert emails |
| `email_recommendations` | BOOLEAN | DEFAULT false | Recommendation emails |
| `default_time_range` | VARCHAR(20) | DEFAULT '7d' | Dashboard time range |
| `default_chart_type` | VARCHAR(20) | DEFAULT 'line' | Preferred chart type |
| `show_recommendations` | BOOLEAN | DEFAULT true | Show recommendations |
| `show_cost` | BOOLEAN | DEFAULT true | Show cost data |
| `high_emissions_threshold_g` | DECIMAL(10,2) | DEFAULT 10.0 | High emission threshold |
| `anomaly_detection_enabled` | BOOLEAN | DEFAULT true | Enable anomaly detection |
| `preferred_models` | TEXT[] | - | Preferred AI models |
| `preferred_regions` | TEXT[] | - | Preferred regions |
| `timezone` | VARCHAR(50) | DEFAULT 'UTC' | User timezone |
| `locale` | VARCHAR(10) | DEFAULT 'en-US' | User locale |
| `updated_at` | TIMESTAMP WITH TZ | DEFAULT now(), ON UPDATE | Last update timestamp |

---

### 12. `project_members`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid4 | Unique identifier |
| `project_id` | UUID | FK → projects.id (CASCADE), NOT NULL | Project ID |
| `user_id` | UUID | FK → users.id (CASCADE), NOT NULL | User ID |
| `role` | VARCHAR(50) | NOT NULL | Role: owner, admin, developer, viewer |
| `can_create_runs` | BOOLEAN | DEFAULT true | Permission to create runs |
| `can_view_api_keys` | BOOLEAN | DEFAULT false | Permission to view API keys |
| `can_manage_limits` | BOOLEAN | DEFAULT false | Permission to manage limits |
| `can_invite_members` | BOOLEAN | DEFAULT false | Permission to invite members |
| `invited_by` | UUID | FK → users.id | Inviter user ID |
| `invited_at` | TIMESTAMP WITH TZ | DEFAULT now() | Invitation timestamp |
| `joined_at` | TIMESTAMP WITH TZ | - | Join timestamp |
| `is_active` | BOOLEAN | DEFAULT true | Active status |

**Unique Constraint:** `(project_id, user_id)`

---

### 13. `audit_log`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid4 | Unique identifier |
| `organization_id` | UUID | FK → organizations.id (CASCADE) | Organization |
| `project_id` | UUID | FK → projects.id (CASCADE) | Project |
| `user_id` | UUID | FK → users.id (SET NULL) | User who performed action |
| `action` | VARCHAR(100) | NOT NULL, INDEX | Action performed |
| `resource_type` | VARCHAR(50) | - | Resource type |
| `resource_id` | UUID | - | Resource ID |
| `old_value` | JSONB | - | Previous value |
| `new_value` | JSONB | - | New value |
| `ip_address` | INET | - | Client IP address |
| `user_agent` | TEXT | - | Client user agent |
| `status` | VARCHAR(20) | DEFAULT 'success' | Action status |
| `error_message` | TEXT | - | Error message if failed |
| `created_at` | TIMESTAMP WITH TZ | DEFAULT now(), INDEX | Action timestamp |

---

### 14. `calibration_profiles`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | UUID | PRIMARY KEY, DEFAULT uuid4 | Unique identifier |
| `hardware_signature` | VARCHAR(255) | NOT NULL, UNIQUE | Hardware identifier |
| `cpu_model` | VARCHAR(255) | - | CPU model name |
| `cpu_alpha` | FLOAT | DEFAULT 1.0 | CPU correction factor alpha |
| `cpu_beta` | FLOAT | DEFAULT 0.0 | CPU correction factor beta |
| `cpu_confidence` | FLOAT | DEFAULT 0.7 | CPU confidence score |
| `gpu_model` | VARCHAR(255) | - | GPU model name |
| `gpu_alpha` | FLOAT | DEFAULT 1.0 | GPU correction factor alpha |
| `gpu_beta` | FLOAT | DEFAULT 0.0 | GPU correction factor beta |
| `gpu_confidence` | FLOAT | DEFAULT 0.8 | GPU confidence score |
| `sample_count` | INTEGER | DEFAULT 0 | Calibration samples |
| `last_validated_at` | TIMESTAMP WITH TZ | - | Last validation timestamp |
| `created_at` | TIMESTAMP WITH TZ | DEFAULT now() | Creation timestamp |

---

### 15. `carbon_intensity_static`

Static carbon intensity fallback data for regions when ElectricityMap API is unavailable.

---

## 🌐 API Endpoints

### Base URL
```
http://localhost:8000
```

### Health Check
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Basic health check |
| GET | `/v1/telemetry/health` | Telemetry service health |

---

### Authentication (`/v1/auth`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/v1/auth/signup` | ❌ | User registration |
| POST | `/v1/auth/login` | ❌ | Login (returns JWT tokens) |
| POST | `/v1/auth/refresh` | 🔑 Refresh Token | Refresh access token |
| GET | `/v1/auth/me` | 🔑 JWT | Get current user info |
| POST | `/v1/auth/logout` | 🔑 JWT | Logout (client-side token deletion) |
| PATCH | `/v1/auth/change-password` | 🔑 JWT | Change password |
| GET | `/v1/auth/google` | ❌ | Google OAuth redirect |
| GET | `/v1/auth/google/callback` | ❌ | Google OAuth callback |
| GET | `/v1/auth/github` | ❌ | GitHub OAuth redirect |
| GET | `/v1/auth/github/callback` | ❌ | GitHub OAuth callback |

---

### Organizations (`/v1/organizations`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/v1/organizations` | 🔑 JWT | Create organization |
| GET | `/v1/organizations` | 🔑 JWT | List all organizations |
| GET | `/v1/organizations/{id}` | 🔑 JWT | Get organization by ID |
| PUT | `/v1/organizations/{id}` | 🔑 JWT | Update organization |
| DELETE | `/v1/organizations/{id}` | 🔑 JWT | Delete organization |

---

### Projects (`/v1/projects`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/v1/projects` | 🔑 JWT | Create project |
| GET | `/v1/projects` | 🔑 JWT | List all projects with stats |
| GET | `/v1/projects/{id}` | 🔑 JWT | Get project by ID |
| PUT | `/v1/projects/{id}` | 🔑 JWT | Update project |
| DELETE | `/v1/projects/{id}` | 🔑 JWT | Delete project |
| GET | `/v1/projects/{id}/export/pdf` | 🔑 JWT | Export project report as PDF |
| GET | `/v1/projects/{id}/export/csv` | 🔑 JWT | Export emissions as CSV |

---

### API Keys (`/v1/projects/{project_id}/keys`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/v1/projects/{project_id}/keys` | 🔑 API Key | Create new API key |
| GET | `/v1/projects/{project_id}/keys` | 🔑 API Key | List all API keys |
| GET | `/v1/keys/{key_id}` | 🔑 API Key | Get API key details |
| PATCH | `/v1/keys/{key_id}` | 🔑 API Key | Update API key (rename, activate/deactivate) |
| DELETE | `/v1/keys/{key_id}` | 🔑 API Key | Revoke/delete API key |
| POST | `/v1/keys/{key_id}/rotate` | 🔑 API Key | Rotate API key (generate new) |

---

### Runs (`/v1/runs`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/v1/runs` | 🔑 API Key | Create a new run (calculates emissions) |
| GET | `/v1/runs/{run_id}` | 🔑 API Key | Get run details |
| PATCH | `/v1/runs/{run_id}` | 🔑 API Key | Update run status |
| POST | `/v1/runs/{run_id}/compute` | 🔑 API Key | Trigger emissions computation |
| GET | `/v1/runs/{run_id}/emissions` | 🔑 API Key | Get computed emissions |

**Create Run Request Body:**
```json
{
  "name": "GPT-4 Completion",
  "model_name": "gpt-4",
  "provider": "openai",
  "input_tokens": 1500,
  "output_tokens": 500,
  "region": "us-east-1",
  "request_type": "completion",
  "run_metadata": {}
}
```

---

### Emissions (`/v1/emissions`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/v1/emissions` | 🔑 API Key | List emissions for a project |
| GET | `/v1/emissions/export` | 🔑 API Key | Export emissions data (CSV/JSON) |

**Query Parameters:**
- `project_id` (required): Project ID
- `start_date`: Filter from date
- `end_date`: Filter to date
- `model_name`: Filter by model
- `limit`: Max results (default 100)
- `offset`: Pagination offset

---

### Dashboard (`/v1/dashboard`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/v1/dashboard/summary` | 🔑 API Key (optional) | High-level metrics |
| GET | `/v1/dashboard/projects` | ❌ | Project summaries |
| GET | `/v1/dashboard/trends` | ❌ | Emissions over time |
| GET | `/v1/dashboard/emissions-by-model` | 🔑 API Key (optional) | Emissions breakdown by AI model |

**Dashboard Summary Response:**
```json
{
  "total_emissions_kg": 29.34,
  "total_energy_kwh": 85.2,
  "total_runs": 808,
  "active_projects": 5,
  "avg_confidence": 0.85,
  "equivalent_trees_planted": 1.5,
  "equivalent_km_driven": 120.5,
  "equivalent_homes_monthly": 0.02,
  "emissions_trend": [...],
  "component_breakdown": {
    "cpu_emissions_g": 5000,
    "gpu_emissions_g": 20000,
    "ram_emissions_g": 3000
  }
}
```

---

### Telemetry (`/v1/telemetry`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/v1/telemetry` | 🔑 API Key | Ingest batch telemetry events from SDK |
| GET | `/v1/telemetry/health` | ❌ | Telemetry health check |

**Telemetry Batch Request:**
```json
{
  "events": [
    {
      "timestamp": "2026-01-31T12:00:01Z",
      "run_id": "uuid",
      "cpu": {"utilization": 0.72, "power_w": 45.1, "method": "rapl"},
      "gpu": {"power_w": 121.4, "utilization": 0.83, "method": "nvml"},
      "ram": {"power_w": 6.1, "memory_gb": 32}
    }
  ]
}
```

---

### Recommendations (`/v1/recommendations`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/v1/recommendations` | 🔑 API Key | Get recommendations for a project |
| GET | `/v1/recommendations/{run_id}` | 🔑 API Key | Get recommendations for a specific run |
| GET | `/v1/projects/{project_id}/recommendations/latest` | 🔑 API Key | Get latest recommendations |

---

### Limits & Alerts (`/v1`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/v1/projects/{project_id}/limits` | 🔑 API Key | Get project limits |
| POST | `/v1/projects/{project_id}/limits` | 🔑 API Key | Set project limits |
| GET | `/v1/projects/{project_id}/usage` | 🔑 API Key | Get current usage |
| GET | `/v1/alerts` | 🔑 JWT | Get user alerts |
| PATCH | `/v1/alerts/{alert_id}/acknowledge` | 🔑 JWT | Mark alert as acknowledged |

---

### Benchmarks (`/v1/benchmarks`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/v1/benchmarks` | ❌ | List all model benchmarks |
| GET | `/v1/benchmarks/{model_name}` | ❌ | Get specific model benchmark |
| GET | `/v1/benchmarks/compare` | ❌ | Compare multiple models |
| GET | `/v1/carbon-intensity` | ❌ | List carbon intensity by region |
| GET | `/v1/carbon-intensity/{zone}` | ❌ | Get specific zone intensity |

---

### Team (`/v1/projects/{project_id}/members`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/v1/projects/{project_id}/members` | 🔑 API Key | Invite team member |
| GET | `/v1/projects/{project_id}/members` | 🔑 API Key | List team members |
| PATCH | `/v1/projects/{project_id}/members/{user_id}` | 🔑 API Key | Update member role |
| DELETE | `/v1/projects/{project_id}/members/{user_id}` | 🔑 API Key | Remove member |

---

## 🔐 Authentication

### JWT Authentication
- Header: `Authorization: Bearer <access_token>`
- Access token expires in 30 minutes (configurable)
- Use refresh token to get new access token

### API Key Authentication
- Header: `X-API-Key: sk_live_xxxxx`
- API keys are project-scoped
- Keys are hashed with SHA256 for storage

---

## 👤 Test Credentials

### Admin User
```
Email: admin@allianz.com
Password: Admin123!
Organization: Allianz Technology
```

### Developer User
```
Email: developer@allianz.com
Password: Dev123!
Organization: Allianz Technology
```

### Analyst User
```
Email: analyst@greentech.com
Password: Analyst123!
Organization: GreenTech Solutions
```

---

## 📊 Seed Data Summary

| Entity | Count |
|--------|-------|
| Organizations | 2 |
| Users | 3 |
| Projects | 5 |
| Model Benchmarks | 13 |
| Runs | ~800 |
| Total Emissions | ~29 kg CO₂ |
| Alerts | 4 |
| Recommendations | 5 |
| API Keys | 3 |

### Projects Created
1. **Claims Processing AI** - DE zone, Claims Operations
2. **Customer Sentiment Analysis** - GB zone, Customer Experience  
3. **Risk Assessment Model** - US zone, Underwriting
4. **Document Intelligence** - FR zone, Operations
5. **Sustainable AI Research** - CH zone, R&D

### Model Benchmarks
- GPT-4, GPT-4-Turbo, GPT-3.5-Turbo (OpenAI)
- Claude-3-Opus, Claude-3-Sonnet, Claude-3-Haiku (Anthropic)
- Gemini-Ultra, Gemini-Pro (Google)
- Llama-3-70B, Llama-3-8B (Meta)
- Mistral-Large, Mistral-7B (Mistral)
- Cohere-Command-R+ (Cohere)

---

## 📁 File Structure

```
backend/
├── main.py                 # FastAPI app entry point
├── config.py               # Settings from env vars
├── database.py             # SQLAlchemy engine & session
├── auth.py                 # API key verification
├── auth_utils.py           # JWT & password utilities
├── seed_data.py            # Database seeding script
├── .env                    # Environment variables
├── models/
│   ├── sql_models.py       # Core models (Org, Project, Run, Emission, APIKey)
│   ├── extended_models.py  # Extended models (User, Alert, Recommendation, etc.)
│   ├── timeseries_models.py # TimescaleDB models (RawMetric)
│   └── schemas.py          # Pydantic schemas
├── routers/
│   ├── auth.py             # Authentication endpoints
│   ├── organizations.py    # Organization CRUD
│   ├── projects.py         # Project CRUD + export
│   ├── api_keys.py         # API key management
│   ├── runs.py             # Run creation & management
│   ├── emissions.py        # Emissions queries & export
│   ├── dashboard.py        # Dashboard analytics
│   ├── telemetry.py        # SDK telemetry ingestion
│   ├── recommendations.py  # Carbon reduction recommendations
│   ├── limits_alerts.py    # Limits & alerts management
│   ├── benchmarks.py       # Model benchmarks & carbon intensity
│   └── team.py             # Team collaboration
└── services/
    ├── emissions_service.py     # Emissions calculation
    ├── recommendations_service.py # Recommendation generation
    └── limits_service.py        # Limits tracking
```

---

## 🚀 Running the Backend

```bash
# Navigate to project
cd C:\Users\Allianz\carbon-platform

# Activate virtual environment (if using)
# .\backend\venv\Scripts\activate

# Start server
python start_server.py
# or
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

# Seed database with test data
python -m backend.seed_data
```

**API Documentation:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

*This documentation should be kept up-to-date whenever changes are made to the backend.*

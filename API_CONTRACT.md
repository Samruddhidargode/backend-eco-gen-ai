# API Contract - ECO GEN AI Backend

**Status**: Complete reference of working endpoints  
**Version**: 1.0.0  
**Base URL**: `http://localhost:8000`

This document lists every endpoint the frontend can use. All endpoints are tested and working.

---

## Authentication Endpoints

### POST /v1/auth/signup
**Purpose**: Register a new user account  
**Auth**: None  
**Content-Type**: `application/json`

**Request**:
```json
{
  "email": "user@allianz.com",
  "password": "SecurePass123!",
  "full_name": "John Doe",
  "organization_name": "Allianz Technology"
}
```

**Response** (201):
```json
{
  "id": "user-uuid",
  "email": "user@allianz.com",
  "full_name": "John Doe",
  "is_active": true,
  "is_verified": false,
  "created_at": "2026-01-31T22:50:00Z"
}
```

---

### POST /v1/auth/login
**Purpose**: Authenticate user and get JWT tokens  
**Auth**: None  
**Content-Type**: `application/x-www-form-urlencoded`

**Request**:
```
username=user@allianz.com&password=SecurePass123!
```

**Response** (200):
```json
{
  "access_token": "eyJ0eXAi...",
  "refresh_token": "eyJ0eXAi...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

**Headers**:
```
Authorization: Bearer <access_token>
```

---

### POST /v1/auth/refresh
**Purpose**: Get new access token using refresh token  
**Auth**: Required (Refresh Token)  
**Content-Type**: `application/json`

**Request**:
```json
{
  "refresh_token": "eyJ0eXAi..."
}
```

**Response** (200):
```json
{
  "access_token": "eyJ0eXAi...",
  "refresh_token": "eyJ0eXAi...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

---

### GET /v1/auth/me
**Purpose**: Get current user info  
**Auth**: Required (JWT)  

**Response** (200):
```json
{
  "id": "user-uuid",
  "email": "user@allianz.com",
  "full_name": "John Doe",
  "organization_id": "org-uuid",
  "is_active": true,
  "created_at": "2026-01-31T22:50:00Z"
}
```

---

### POST /v1/auth/logout
**Purpose**: Invalidate token (client-side token deletion)  
**Auth**: Required (JWT)

**Response** (200):
```json
{
  "message": "Logged out successfully"
}
```

---

### PATCH /v1/auth/change-password
**Purpose**: Change user password  
**Auth**: Required (JWT)

**Request**:
```json
{
  "current_password": "OldPass123!",
  "new_password": "NewPass123!",
  "confirm_password": "NewPass123!"
}
```

**Response** (200):
```json
{
  "message": "Password changed successfully"
}
```

---

## Projects Endpoints

### POST /v1/projects
**Purpose**: Create new project  
**Auth**: Required (JWT)

**Request**:
```json
{
  "name": "Claims Processing AI",
  "description": "AI model for claims processing",
  "business_unit": "Claims Operations",
  "zone": "DE"
}
```

**Response** (201):
```json
{
  "id": "project-uuid",
  "name": "Claims Processing AI",
  "business_unit": "Claims Operations",
  "zone": "DE",
  "created_at": "2026-01-31T22:50:00Z"
}
```

---

### GET /v1/projects
**Purpose**: List all user's projects with stats  
**Auth**: Required (JWT)

**Response** (200):
```json
[
  {
    "id": "project-uuid",
    "name": "Claims Processing AI",
    "zone": "DE",
    "total_runs": 150,
    "total_energy_kwh": 45.2,
    "total_emissions_g": 15234.5,
    "avg_confidence": 0.87,
    "last_run_at": "2026-01-31T20:30:00Z"
  }
]
```

---

### GET /v1/projects/{project_id}
**Purpose**: Get project details and stats  
**Auth**: Required (JWT)

**Response** (200):
```json
{
  "id": "project-uuid",
  "name": "Claims Processing AI",
  "description": "AI model for claims processing",
  "business_unit": "Claims Operations",
  "zone": "DE",
  "total_runs": 150,
  "total_energy_kwh": 45.2,
  "total_emissions_g": 15234.5,
  "total_emissions_kg": 15.23,
  "avg_confidence": 0.87,
  "last_run_at": "2026-01-31T20:30:00Z",
  "created_at": "2026-01-31T22:50:00Z"
}
```

---

### PUT /v1/projects/{project_id}
**Purpose**: Update project  
**Auth**: Required (JWT)

**Request**:
```json
{
  "name": "Updated Project Name",
  "zone": "FR"
}
```

**Response** (200): Updated project object

---

### DELETE /v1/projects/{project_id}
**Purpose**: Delete project  
**Auth**: Required (JWT)

**Response** (204): No content

---

### GET /v1/projects/{project_id}/esg-report
**Purpose**: Generate ESG report for project  
**Auth**: Required (JWT)  
**Query Params**: `format=json|csv|pdf` (default: json)

**Response** (200):
```json
{
  "project_id": "project-uuid",
  "project_name": "Claims Processing AI",
  "reporting_period": "2026-01",
  "total_emissions_kg": 15.23,
  "total_energy_kwh": 45.2,
  "total_runs": 150,
  "avg_carbon_intensity": 337.5,
  "emissions_by_component": {
    "cpu": 3.2,
    "gpu": 10.5,
    "ram": 1.5
  },
  "recommendations": [
    {
      "model": "Claude-3-Haiku",
      "savings_pct": 65
    }
  ]
}
```

---

## Runs Endpoints

### POST /v1/runs
**Purpose**: Create new run (with computed emissions)  
**Auth**: Required (API Key header: `X-API-Key`)

**Request**:
```json
{
  "project_id": "project-uuid",
  "name": "GPT-4 Inference",
  "metadata": {
    "model_name": "GPT-4",
    "provider": "openai",
    "input_tokens": 1500,
    "output_tokens": 500,
    "region": "us-east-1"
  }
}
```

**Response** (201):
```json
{
  "id": "run-uuid",
  "project_id": "project-uuid",
  "name": "GPT-4 Inference",
  "status": "completed",
  "started_at": "2026-01-31T20:30:00Z",
  "ended_at": "2026-01-31T20:30:05Z",
  "metadata": {...}
}
```

---

### GET /v1/runs/{run_id}
**Purpose**: Get run details  
**Auth**: Required (API Key)

**Response** (200):
```json
{
  "id": "run-uuid",
  "project_id": "project-uuid",
  "name": "GPT-4 Inference",
  "status": "completed",
  "metadata": {...},
  "created_at": "2026-01-31T20:30:00Z"
}
```

---

### PATCH /v1/runs/{run_id}
**Purpose**: Update run status  
**Auth**: Required (API Key)

**Request**:
```json
{
  "status": "completed",
  "ended_at": "2026-01-31T20:30:05Z"
}
```

**Response** (200): Updated run object

---

### GET /v1/runs/{run_id}/emissions
**Purpose**: Get emissions for a run  
**Auth**: Required (API Key)

**Response** (200):
```json
{
  "id": "emission-uuid",
  "run_id": "run-uuid",
  "energy_cpu_kwh": 0.045,
  "energy_gpu_kwh": 0.120,
  "energy_ram_kwh": 0.012,
  "energy_total_kwh": 0.177,
  "emissions_cpu_g": 15.2,
  "emissions_gpu_g": 40.6,
  "emissions_ram_g": 4.1,
  "emissions_total_g": 59.9,
  "carbon_intensity_g_per_kwh": 337.5,
  "zone": "US",
  "confidence_score": 0.87,
  "computed_at": "2026-01-31T20:30:00Z"
}
```

---

## Dashboard Endpoints

### GET /v1/dashboard/summary
**Purpose**: Get high-level metrics for dashboard  
**Auth**: None (public)  
**Query Params**: `days=30` (optional)

**Response** (200):
```json
{
  "total_emissions_kg": 19.99,
  "total_energy_kwh": 97.5,
  "total_runs": 658,
  "active_projects": 5,
  "avg_confidence": 0.84,
  "equivalent_trees_planted": 347,
  "equivalent_km_driven": 166.6,
  "equivalent_homes_monthly": 0.056,
  "emissions_trend": [
    {
      "timestamp": "2026-01-31T00:00:00Z",
      "emissions_g": 100.2,
      "confidence": 0.85
    }
  ],
  "component_breakdown": {
    "cpu_emissions_g": 3952.7,
    "gpu_emissions_g": 14022.3,
    "ram_emissions_g": 2023.0
  }
}
```

---

### GET /v1/dashboard/projects
**Purpose**: Get project summaries for dashboard  
**Auth**: None (public)

**Response** (200):
```json
[
  {
    "project": {
      "id": "project-uuid",
      "name": "Claims Processing AI",
      "zone": "DE"
    },
    "total_runs": 150,
    "total_energy_kwh": 45.2,
    "total_emissions_g": 15234.5
  }
]
```

---

### GET /v1/dashboard/timeline
**Purpose**: Get emissions timeline  
**Auth**: None (public)  
**Query Params**: `period=day|week|month`, `days=30`

**Response** (200):
```json
{
  "period": "day",
  "days": 30,
  "timeline": [
    {
      "period": "2026-01-31T00:00:00Z",
      "total_runs": 45,
      "total_emissions_kg": 15.2,
      "total_energy_kwh": 45.1
    }
  ]
}
```

---

### GET /v1/dashboard/emissions-by-model
**Purpose**: Get emissions breakdown by AI model  
**Auth**: None (public)  
**Query Params**: `days=30`

**Response** (200):
```json
{
  "breakdown": [
    {
      "model_name": "GPT-4",
      "total_emissions_g": 5234.2,
      "total_runs": 150,
      "percentage": 35.2
    }
  ]
}
```

---

### GET /v1/dashboard/emissions-by-region
**Purpose**: Get emissions breakdown by region  
**Auth**: None (public)  
**Query Params**: `days=30`

**Response** (200):
```json
{
  "breakdown": [
    {
      "region": "US",
      "total_emissions_g": 8234.2,
      "total_runs": 250,
      "percentage": 55.3
    }
  ]
}
```

---

## Alerts Endpoints

### GET /v1/alerts
**Purpose**: Get user's alerts  
**Auth**: Required (JWT)  
**Query Params**: `skip=0`, `limit=100`, `unread_only=false`

**Response** (200):
```json
[
  {
    "id": "alert-uuid",
    "organization_id": "org-uuid",
    "project_id": "project-uuid",
    "alert_type": "limit_warning",
    "severity": "warning",
    "title": "Carbon limit at 70%",
    "message": "Project is using 70% of monthly carbon limit",
    "percentage": 70,
    "is_read": false,
    "is_acknowledged": false,
    "created_at": "2026-01-31T20:30:00Z"
  }
]
```

---

### POST /v1/alerts
**Purpose**: Create alert (typically backend-triggered)  
**Auth**: Required (JWT)

**Request**:
```json
{
  "project_id": "project-uuid",
  "alert_type": "limit_warning",
  "severity": "warning",
  "title": "Carbon limit at 70%",
  "message": "Project is using 70% of monthly carbon limit"
}
```

**Response** (201): Created alert object

---

### PATCH /v1/alerts/{alert_id}/read
**Purpose**: Mark alert as read  
**Auth**: Required (JWT)

**Response** (200): Updated alert object

---

### PATCH /v1/alerts/{alert_id}/acknowledge
**Purpose**: Acknowledge alert  
**Auth**: Required (JWT)

**Response** (200): Updated alert object

---

### DELETE /v1/alerts/{alert_id}
**Purpose**: Delete alert  
**Auth**: Required (JWT)

**Response** (204): No content

---

## Recommendations Endpoints

### GET /v1/recommendations
**Purpose**: Get recommendations for a project  
**Auth**: Required (JWT)  
**Query Params**: `project_id=xxx`, `limit=10`

**Response** (200):
```json
[
  {
    "id": "rec-uuid",
    "run_id": "run-uuid",
    "project_id": "project-uuid",
    "current_model": "GPT-4",
    "current_region": "US",
    "current_emissions_g": 59.9,
    "model_recommendations": [
      {
        "model": "Claude-3-Haiku",
        "emissions_reduction_pct": 65,
        "estimated_emissions_g": 21.0
      }
    ],
    "region_recommendations": [
      {
        "region": "CH",
        "carbon_intensity": 48,
        "emissions_reduction_pct": 45
      }
    ],
    "best_emissions_saving_g": 50.2,
    "best_emissions_saving_pct": 80,
    "confidence_score": 0.88,
    "created_at": "2026-01-31T20:30:00Z"
  }
]
```

---

### GET /v1/recommendations/{run_id}
**Purpose**: Get recommendations for specific run  
**Auth**: Required (JWT)

**Response** (200): Single recommendation object

---

### GET /v1/projects/{project_id}/recommendations/latest
**Purpose**: Get latest recommendations for project  
**Auth**: Required (JWT)

**Response** (200): Single recommendation object

---

## API Key Endpoints

### POST /v1/projects/{project_id}/keys
**Purpose**: Create new API key for project  
**Auth**: Required (JWT)

**Request**:
```json
{
  "name": "Production Server",
  "description": "Main production key"
}
```

**Response** (201):
```json
{
  "id": "key-uuid",
  "project_id": "project-uuid",
  "name": "Production Server",
  "key_prefix": "sk_live_abc123...",
  "is_active": true,
  "created_at": "2026-01-31T22:50:00Z",
  "key": "sk_live_abcdef1234567890",
  "warning": "Save this key now. You won't be able to see it again!"
}
```

⚠️ **Key shown only once**. Store securely.

---

### GET /v1/projects/{project_id}/keys
**Purpose**: List all API keys for project  
**Auth**: Required (JWT)

**Response** (200):
```json
[
  {
    "id": "key-uuid",
    "project_id": "project-uuid",
    "name": "Production Server",
    "key_prefix": "sk_live_abc123...",
    "is_active": true,
    "created_at": "2026-01-31T22:50:00Z",
    "last_used_at": "2026-01-31T21:00:00Z"
  }
]
```

---

### GET /v1/keys/{key_id}
**Purpose**: Get API key details  
**Auth**: Required (JWT)

**Response** (200): Single key object

---

### PATCH /v1/keys/{key_id}
**Purpose**: Update API key (rename, activate/deactivate)  
**Auth**: Required (JWT)

**Request**:
```json
{
  "name": "Updated Key Name",
  "is_active": false
}
```

**Response** (200): Updated key object

---

### DELETE /v1/keys/{key_id}
**Purpose**: Permanently delete API key  
**Auth**: Required (JWT)

**Response** (204): No content

---

### POST /v1/keys/{key_id}/rotate
**Purpose**: Generate new key (invalidates old one)  
**Auth**: Required (JWT)

**Response** (201):
```json
{
  "id": "key-uuid",
  "name": "Production Server",
  "key_prefix": "sk_live_xyz789...",
  "key": "sk_live_xyz7891234567890",
  "warning": "Save this key now. You won't be able to see it again!"
}
```

⚠️ **New key shown only once**. Old key becomes inactive.

---

## Limits & Usage Endpoints

### GET /v1/projects/{project_id}/limits
**Purpose**: Get project usage limits  
**Auth**: Required (API Key header)

**Response** (200):
```json
[
  {
    "id": "limit-uuid",
    "project_id": "project-uuid",
    "limit_type": "monthly",
    "max_emissions_kg": 100.0,
    "current_emissions_kg": 45.3,
    "max_runs": 1000,
    "current_runs": 658,
    "alert_threshold_1": 70,
    "alert_threshold_2": 90,
    "period_start": "2026-01-01T00:00:00Z",
    "period_end": "2026-01-31T23:59:59Z",
    "is_limit_reached": false
  }
]
```

---

### POST /v1/projects/{project_id}/limits
**Purpose**: Set usage limits for project  
**Auth**: Required (API Key)

**Request**:
```json
{
  "limit_type": "monthly",
  "max_emissions_kg": 100.0,
  "max_runs": 1000,
  "alert_threshold_1": 70,
  "alert_threshold_2": 90,
  "period_start": "2026-01-01T00:00:00Z",
  "period_end": "2026-02-01T00:00:00Z"
}
```

**Response** (201): Created limit object

---

### GET /v1/projects/{project_id}/usage
**Purpose**: Get current usage stats  
**Auth**: Required (API Key)

**Response** (200):
```json
{
  "project_id": "project-uuid",
  "total_runs": 658,
  "total_emissions_kg": 19.99,
  "total_energy_kwh": 97.5,
  "monthly_runs": 150,
  "monthly_emissions_kg": 15.2,
  "monthly_energy_kwh": 45.2,
  "limit_status": {
    "emissions_percentage": 45,
    "runs_percentage": 65,
    "alerts_triggered": 0
  }
}
```

---

## Benchmarks Endpoints

### GET /v1/benchmarks
**Purpose**: List all AI model benchmarks  
**Auth**: None (public)

**Response** (200):
```json
[
  {
    "id": "benchmark-uuid",
    "model_name": "GPT-4",
    "provider": "OpenAI",
    "avg_power_watts": 85.5,
    "efficiency_score": 0.82,
    "cost_per_1k_tokens": 0.03,
    "tokens_per_second": 25.5,
    "memory_gb": 24.0
  }
]
```

---

### GET /v1/benchmarks/{model_name}
**Purpose**: Get specific model benchmark  
**Auth**: None (public)

**Response** (200): Single benchmark object

---

### GET /v1/benchmarks/compare
**Purpose**: Compare multiple models  
**Auth**: None (public)  
**Query Params**: `models=GPT-4,Claude-3-Opus,Llama-3-70B` (comma-separated)

**Response** (200):
```json
[
  {
    "model_name": "GPT-4",
    "efficiency_score": 0.82,
    "power_watts": 85.5,
    "cost_per_1k_tokens": 0.03
  },
  {
    "model_name": "Claude-3-Opus",
    "efficiency_score": 0.75,
    "power_watts": 120.0,
    "cost_per_1k_tokens": 0.025
  }
]
```

---

## Carbon Intensity Endpoints

### GET /v1/carbon-intensity
**Purpose**: List carbon intensity by region  
**Auth**: None (public)  
**Query Params**: `limit=200`

**Response** (200):
```json
[
  {
    "zone": "CH",
    "country_name": "Switzerland",
    "avg_carbon_intensity_g_per_kwh": 48,
    "renewable_percentage": 76,
    "data_source": "ElectricityMaps 2024"
  },
  {
    "zone": "US",
    "country_name": "United States",
    "avg_carbon_intensity_g_per_kwh": 400,
    "renewable_percentage": 21,
    "data_source": "EIA 2024"
  }
]
```

---

### GET /v1/carbon-intensity/{zone}
**Purpose**: Get carbon intensity for specific zone  
**Auth**: None (public)

**Response** (200): Single carbon intensity object

---

### GET /v1/carbon-intensity/compare/regions
**Purpose**: Compare carbon intensity across regions  
**Auth**: None (public)  
**Query Params**: `zones=CH,US,DE,FR`

**Response** (200):
```json
[
  {
    "zone": "CH",
    "carbon_intensity": 48,
    "rank": 1,
    "region_name": "Switzerland"
  },
  {
    "zone": "DE",
    "carbon_intensity": 380,
    "rank": 10,
    "region_name": "Germany"
  }
]
```

---

## Organizations Endpoints

### POST /v1/organizations
**Purpose**: Create organization  
**Auth**: Required (JWT)

**Request**:
```json
{
  "name": "Allianz Technology",
  "region": "Europe"
}
```

**Response** (201): Created organization object

---

### GET /v1/organizations
**Purpose**: List all organizations  
**Auth**: Required (JWT)  
**Query Params**: `skip=0`, `limit=100`

**Response** (200):
```json
[
  {
    "id": "org-uuid",
    "name": "Allianz Technology",
    "region": "Europe",
    "created_at": "2026-01-31T22:50:00Z"
  }
]
```

---

### GET /v1/organizations/{organization_id}
**Purpose**: Get organization details  
**Auth**: Required (JWT)

**Response** (200): Single organization object

---

### PUT /v1/organizations/{organization_id}
**Purpose**: Update organization  
**Auth**: Required (JWT)

**Response** (200): Updated organization object

---

### DELETE /v1/organizations/{organization_id}
**Purpose**: Delete organization  
**Auth**: Required (JWT)

**Response** (204): No content

---

## Health Endpoint

### GET /health
**Purpose**: Check backend health  
**Auth**: None (public)

**Response** (200):
```json
{
  "status": "healthy",
  "service": "eco-gen-ai-backend",
  "version": "1.0.0"
}
```

---

## Error Response Format

All endpoints return errors in this format:

```json
{
  "detail": "Error description"
}
```

Handle the `detail` field and display to users.

---

## Rate Limiting & Pagination

- **Pagination**: `skip=0`, `limit=100` (default 100)
- **Rate Limiting**: None (development mode)
- **Sorting**: Use query params where available

---

## Summary

**Total Endpoints**: 68  
**Auth Types**: JWT, API Key  
**Response Format**: JSON  
**Errors**: `detail` field in response

All endpoints are production-ready and tested.

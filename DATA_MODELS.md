# Data Models - ECO GEN AI Backend

**Status**: Documentation-only (no code changes)  
**Purpose**: Describe entities and relationships from frontend perspective

Frontend receives data from backend in the exact shapes described here.

---

## User

**What it is**: A person who can login and view dashboards.

**Key Fields**:
- `id` (UUID): Unique identifier
- `email` (string): Login credential
- `full_name` (string): Display name
- `organization_id` (UUID): Which organization this user belongs to
- `is_active` (boolean): Can user login?
- `is_verified` (boolean): Email verified?
- `created_at` (ISO timestamp): Account creation time

**Relationships**:
- Belongs to one `Organization`
- Can create multiple `Projects`
- Can view `Alerts` in their organization

**Frontend Visibility**: User data shown in:
- Top bar (current user name)
- Settings page
- Team member lists
- Alert acknowledgements

---

## Organization

**What it is**: A company or team that owns projects.

**Key Fields**:
- `id` (UUID): Unique identifier
- `name` (string): Organization name (e.g., "Allianz Technology")
- `region` (string): Geographic region (e.g., "Europe")
- `created_at` (ISO timestamp): Creation time
- `updated_at` (ISO timestamp): Last update time

**Relationships**:
- Has many `Users`
- Has many `Projects` (via users' projects)
- Has many `Alerts` (triggered for org)

**Frontend Visibility**: 
- Organization selector (if multi-org)
- Project list (all projects in org)
- Settings page
- Team members list

---

## Project

**What it is**: A container for AI workloads and their carbon tracking.

**Key Fields**:
- `id` (UUID): Unique identifier
- `organization_id` (UUID): Which organization owns it
- `name` (string): Project name
- `description` (string): What the project does
- `business_unit` (string): Which team/department
- `zone` (string): Geographic zone code (e.g., "DE", "US", "CH")
- `created_at` (ISO timestamp)
- `updated_at` (ISO timestamp)

**Computed Stats** (when fetched):
- `total_runs` (number): How many AI runs executed
- `total_energy_kwh` (float): Total energy consumed
- `total_emissions_g` (float): Total carbon in grams
- `total_emissions_kg` (float): Total carbon in kilograms
- `avg_confidence` (float): Average accuracy of emissions estimates
- `last_run_at` (ISO timestamp): When was last AI run executed

**Relationships**:
- Belongs to one `Organization`
- Has many `Runs` (AI computations)
- Has many `Emissions` (via runs)
- Has many `APIKeys` (for programmatic access)
- Has many `Alerts` (triggered when limits exceeded)
- Has many `Recommendations` (improvement suggestions)
- Has usage `Limits` (max carbon, max runs, etc.)

**Frontend Visibility**:
- Project list page
- Project detail page
- Dashboard cards
- Alert triggers

---

## Run

**What it is**: A single AI computation (e.g., one GPT-4 inference).

**Key Fields**:
- `id` (UUID): Unique identifier
- `project_id` (UUID): Which project this run belongs to
- `name` (string): Run description (e.g., "GPT-4 Claims Analysis")
- `status` (string): One of: `running`, `completed`, `failed`
- `started_at` (ISO timestamp): When execution began
- `ended_at` (ISO timestamp): When execution ended
- `metadata` (object): Custom data, includes:
  - `model_name` (string): e.g., "GPT-4"
  - `provider` (string): e.g., "openai"
  - `input_tokens` (number)
  - `output_tokens` (number)
  - `region` (string): Where the AI ran
  - `duration_seconds` (float)
- `created_at` (ISO timestamp)

**Relationships**:
- Belongs to one `Project`
- Has one `Emissions` (carbon calculation)
- May have one `Recommendation` (improvement suggestion)

**Frontend Visibility**:
- Runs list page
- Detailed run view
- Dashboard timeline
- Emissions breakdown

---

## Emission

**What it is**: The carbon footprint calculation for a single run.

**Key Fields**:
- `id` (UUID): Unique identifier
- `run_id` (UUID): Which run this measures
- `energy_cpu_kwh` (float): CPU energy consumption
- `energy_gpu_kwh` (float): GPU energy consumption
- `energy_ram_kwh` (float): RAM energy consumption
- `energy_total_kwh` (float): Sum of above
- `emissions_cpu_g` (float): CPU carbon in grams
- `emissions_gpu_g` (float): GPU carbon in grams
- `emissions_ram_g` (float): RAM carbon in grams
- `emissions_total_g` (float): Total carbon in grams
- `carbon_intensity_g_per_kwh` (float): Regional carbon factor
- `zone` (string): Where computation ran (e.g., "US", "CH")
- `confidence_score` (float): Overall accuracy (0-1)
- `confidence_cpu` (float): CPU confidence (0-1)
- `confidence_gpu` (float): GPU confidence (0-1)
- `confidence_ram` (float): RAM confidence (0-1)
- `computed_at` (ISO timestamp): When calculated

**Relationships**:
- Belongs to one `Run` (1:1 relationship)

**Frontend Visibility**:
- Emissions detail view
- Charts and graphs
- Dashboard totals
- Comparison views

---

## Alert

**What it is**: A notification when something significant happens.

**Key Fields**:
- `id` (UUID): Unique identifier
- `organization_id` (UUID): Organization this alert belongs to
- `project_id` (UUID): Optional, which project triggered it
- `alert_type` (string): One of:
  - `limit_warning` (approaching limit)
  - `limit_reached` (limit exceeded)
  - `high_emissions` (single run very high)
- `severity` (string): One of: `info`, `warning`, `critical`
- `title` (string): Short alert summary
- `message` (string): Detailed explanation
- `percentage` (number): How much of limit used (0-100)
- `is_read` (boolean): User has seen it?
- `is_acknowledged` (boolean): User confirmed they saw it?
- `acknowledged_by` (UUID): Which user acknowledged it?
- `acknowledged_at` (ISO timestamp): When acknowledged
- `created_at` (ISO timestamp)
- `expires_at` (ISO timestamp): When alert expires

**Relationships**:
- Belongs to one `Organization`
- May belong to one `Project`
- May belong to one `Run`

**Frontend Visibility**:
- Alerts list/notification center
- Dashboard alert cards
- Alert detail page
- Read/acknowledge actions

---

## Limit

**What it is**: Usage constraints for a project (e.g., "max 100 kg CO₂ per month").

**Key Fields**:
- `id` (UUID): Unique identifier
- `project_id` (UUID): Which project this limits
- `limit_type` (string): One of: `daily`, `weekly`, `monthly`, `total`
- `max_emissions_kg` (float): Maximum carbon allowed
- `current_emissions_kg` (float): Carbon used so far
- `max_energy_kwh` (float): Maximum energy allowed
- `current_energy_kwh` (float): Energy used so far
- `max_runs` (integer): Maximum runs allowed
- `current_runs` (integer): Runs executed so far
- `alert_threshold_1` (number): % at which to warn (default 70)
- `alert_threshold_2` (number): % at which to warn again (default 90)
- `alert_threshold_3` (number): % for critical (default 100)
- `period_start` (ISO timestamp): When period begins
- `period_end` (ISO timestamp): When period ends
- `is_limit_reached` (boolean): Has limit been exceeded?
- `stop_runs_on_limit` (boolean): Should API reject new runs?
- `created_at` (ISO timestamp)
- `updated_at` (ISO timestamp)

**Relationships**:
- Belongs to one `Project`

**Frontend Visibility**:
- Project settings page
- Usage dashboard
- Alert triggers
- Progress bars showing % of limit used

---

## Recommendation

**What it is**: AI-generated suggestion to reduce carbon emissions.

**Key Fields**:
- `id` (UUID): Unique identifier
- `run_id` (UUID): Which run this was generated for
- `project_id` (UUID): Which project
- `current_model` (string): Current AI model (e.g., "GPT-4")
- `current_region` (string): Current region (e.g., "US")
- `current_emissions_g` (float): Current carbon output
- `model_recommendations` (array): Alternative models:
  ```json
  [
    {
      "model": "Claude-3-Haiku",
      "emissions_reduction_pct": 65,
      "estimated_emissions_g": 21.0,
      "reason": "Lower power consumption"
    }
  ]
  ```
- `region_recommendations` (array): Alternative regions:
  ```json
  [
    {
      "region": "CH",
      "carbon_intensity": 48,
      "emissions_reduction_pct": 45,
      "reason": "Swiss hydro power"
    }
  ]
  ```
- `combined_recommendations` (array): Best model + region combo:
  ```json
  [
    {
      "model": "Claude-3-Haiku",
      "region": "CH",
      "combined_reduction_pct": 80,
      "reason": "Best combination"
    }
  ]
  ```
- `best_emissions_saving_g` (float): Max carbon reduction possible
- `best_emissions_saving_pct` (float): As percentage
- `best_cost_saving_usd` (float): Cost savings if applicable
- `annual_emissions_kg` (float): Projected yearly emissions
- `annual_savings_kg` (float): Projected yearly savings
- `trees_equivalent` (float): How many trees to offset
- `confidence_score` (float): How confident (0-1)
- `created_at` (ISO timestamp)
- `expires_at` (ISO timestamp)

**Relationships**:
- Belongs to one `Run`
- Belongs to one `Project`

**Frontend Visibility**:
- Recommendations page
- Run detail page
- Dashboard cards
- Improvement suggestions

---

## APIKey

**What it is**: Credentials for programmatic access to project data.

**Key Fields**:
- `id` (UUID): Unique identifier
- `project_id` (UUID): Which project this key accesses
- `name` (string): Human-friendly name (e.g., "Production Server")
- `key_prefix` (string): First 15 chars shown (e.g., "sk_live_abc123...")
- `is_active` (boolean): Can this key be used?
- `created_at` (ISO timestamp): When generated
- `last_used_at` (ISO timestamp): Last API call using this key

**Special Note**:
- Full key (`sk_live_...`) only shown **once** at creation
- Cannot be recovered if lost
- Must be rotated to get new key
- Prefix used to identify which key made API call

**Relationships**:
- Belongs to one `Project`

**Frontend Visibility**:
- API Keys management page
- Key list with prefix, created date, last used
- Create new key form
- Rotate key form
- Delete key confirmation

---

## ModelBenchmark

**What it is**: Performance data for AI models (power, efficiency, cost).

**Key Fields**:
- `id` (UUID): Unique identifier
- `model_name` (string): Model ID (e.g., "GPT-4")
- `provider` (string): Company (e.g., "OpenAI")
- `model_family` (string): Family (e.g., "GPT")
- `avg_power_watts` (float): Average power consumption
- `efficiency_score` (float): 0-1 rating (1 = most efficient)
- `cost_per_1k_tokens` (float): $/1000 tokens
- `tokens_per_second` (float): Processing speed
- `memory_gb` (float): Memory requirement
- `is_active` (boolean): Current model?

**Frontend Visibility**:
- Benchmarks comparison page
- Model selection (for recommendations)
- Efficiency ratings
- Cost vs. emissions trade-offs

---

## CarbonIntensity

**What it is**: Regional electricity carbon emissions factor.

**Key Fields**:
- `zone` (string): Region code (e.g., "CH", "US", "DE")
- `country_name` (string): Full name (e.g., "Switzerland")
- `avg_carbon_intensity_g_per_kwh` (float): Emissions per unit energy
- `renewable_percentage` (float): % of power from renewables
- `data_source` (string): Where data comes from

**Frontend Visibility**:
- Region selection in project settings
- Carbon intensity maps/rankings
- Recommendation rationale (why certain regions are greener)

---

## Entity Relationships Summary

```
Organization
├── Users (many)
├── Projects (many via users)
│   ├── Runs (many)
│   │   ├── Emissions (one)
│   │   └── Recommendations (one)
│   ├── APIKeys (many)
│   ├── Limits (many)
│   └── Alerts (many)
└── Alerts (many)

Alerts
└── References: Organization, Project (optional), Run (optional)

Recommendations
├── Run (one)
└── Project (one)

APIKey
└── Project (one)

ModelBenchmark (standalone, referenced in Recommendations)

CarbonIntensity (standalone, referenced in Recommendations)
```

---

## Data Types

### Timestamps
Always ISO 8601 format: `2026-01-31T22:50:00Z`

### Floats
Energy: kWh (kilowatt-hours)  
Emissions: g (grams) or kg (kilograms)  
Confidence: 0.0 to 1.0  
Percentage: 0.0 to 100.0  
Cost: USD

### UUID
All IDs are UUID v4 strings: `550e8400-e29b-41d4-a716-446655440000`

---

## Null/Missing Fields

Frontend must handle:
- Optional fields may be `null`
- Array fields may be empty `[]`
- Some fields only appear after certain actions

Example: `last_used_at` is `null` until API key is actually used.

---

## Data Ownership

**Backend owns**: All calculations, aggregations, relationships  
**Frontend must not**: Recalculate totals, modify values, duplicate business logic

If data looks wrong, it's a backend issue.

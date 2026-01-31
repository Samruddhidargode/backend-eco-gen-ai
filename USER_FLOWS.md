# User Flows - ECO GEN AI Frontend

**Status**: Documentation-only (no code changes)  
**Purpose**: Map how users navigate through the system step-by-step

These flows describe what backend endpoints are called and what data is shown.

---

## Flow 1: Signup & First Login

**Actors**: New user (no account)  
**Entry Point**: Landing page → "Sign Up" button  
**Exit Point**: Dashboard with no projects yet  
**Time**: 2-3 minutes

### Step-by-step:

1. **User lands on signup page**
   - Shows form: email, password, full name
   - Terms of service checkbox
   - No project creation yet

2. **User fills form and clicks "Sign Up"**
   - Frontend validates: email format, password strength
   - API Call: `POST /api/v1/auth/signup`
   - Body:
     ```json
     {
       "email": "alice@allianz.com",
       "password": "SecurePass123!",
       "full_name": "Alice Schmidt"
     }
     ```
   - Backend creates: User, Organization
   - Response includes: `access_token`, `refresh_token`

3. **Frontend stores tokens**
   - Saves `access_token` to localStorage
   - Sets auth header for future requests
   - Redirects to onboarding

4. **User completes onboarding** (optional)
   - Sets organization name
   - Sets primary region/zone
   - Creates first project

5. **User is shown dashboard**
   - Empty projects list
   - "Create Project" button is prominent
   - No runs, no emissions yet

### Backend Endpoints Used:
- `POST /auth/signup` - Create account
- `POST /auth/login` (if returning) - Get tokens
- Optional: `GET /projects/list` (empty)

### Data Shown:
- Current user email (from token)
- Organization name
- Empty project list

---

## Flow 2: Create First Project

**Actors**: Logged-in user  
**Entry Point**: Dashboard → "Create Project" button  
**Exit Point**: Project detail page (empty, no runs)  
**Time**: 1-2 minutes

### Step-by-step:

1. **User clicks "Create Project"**
   - Modal/form appears
   - Fields: Name, Description, Business Unit, Zone
   - Zone dropdown populated from database

2. **User fills form**
   - Example:
     ```json
     {
       "name": "LLM Claims Analysis",
       "description": "GPT-4 usage for insurance claims",
       "business_unit": "Claims Team",
       "zone": "CH"  // Switzerland
     }
     ```

3. **Frontend validates and submits**
   - API Call: `POST /projects/create`
   - Headers: `Authorization: Bearer {access_token}`
   - Response includes: `project_id`

4. **Frontend redirects to project detail**
   - Shows project name, description, stats
   - No runs yet (total = 0)
   - Shows API keys section (empty)
   - Shows limits section (no limits set)

### Backend Endpoints Used:
- `POST /projects/create` - Create project
- `GET /projects/list` - Refresh list

### Data Shown:
- Project name, description, business unit
- Zone (region)
- Total runs: 0
- Total emissions: 0 kg
- Created timestamp

---

## Flow 3: Generate API Key (to start tracking)

**Actors**: Project owner  
**Entry Point**: Project detail page → "API Keys" section  
**Exit Point**: Copy key modal with full `sk_live_...` key  
**Time**: 30 seconds

### Step-by-step:

1. **User navigates to project settings → API Keys**
   - Shows existing keys with prefixes only
   - "Create New Key" button visible

2. **User clicks "Create New Key"**
   - Modal shows: Name field
   - User enters: "Production Server"

3. **Frontend submits**
   - API Call: `POST /api-keys/create`
   - Body:
     ```json
     {
       "project_id": "...",
       "name": "Production Server"
     }
     ```

4. **Backend returns full key** (only shown once!)
   - Response:
     ```json
     {
       "id": "...",
       "key": "<REDACTED_API_KEY>",
       "key_prefix": "<REDACTED_API_KEY>",
       "name": "Production Server",
       "created_at": "2026-01-31T22:50:00Z"
     }
     ```

5. **Frontend shows "Copy to Clipboard" dialog**
   - Large warning: "Store this key securely. It won't be shown again."
   - Copy button
   - When closed, key is no longer visible

6. **Key is added to list** (prefix only)
   - Shows: name, prefix, created date, "Copy", "Rotate", "Delete"

### Backend Endpoints Used:
- `POST /api-keys/create` - Generate new key
- `GET /api-keys/list` - Show all keys for project

### Important Rules:
- Full key shown **ONLY AT CREATION**
- Can only see prefix afterward
- Lost keys must be rotated (generates new key, old key stopped)

---

## Flow 4: Track First AI Run (Via API)

**Actors**: Application (using API key)  
**Entry Point**: External system calls API  
**Exit Point**: Run shows up in dashboard  
**Time**: Real-time

### Step-by-step:

1. **External app generates access**
   - Uses API key as auth
   - Example: Python script, Node server, etc.

2. **External app calls run creation**
   - API Call: `POST /runs/create`
   - Header: `Authorization: Bearer <API_KEY>` or custom header
   - Body:
     ```json
     {
       "project_id": "...",
       "name": "GPT-4 Claim 12345",
       "metadata": {
         "model_name": "GPT-4",
         "provider": "OpenAI",
         "input_tokens": 1500,
         "output_tokens": 500,
         "region": "US",
         "duration_seconds": 2.5
       }
     }
     ```

3. **Backend creates Run + calculates Emissions**
   - Fetches carbon intensity for region (US)
   - Calculates energy: CPU, GPU, RAM
   - Calculates emissions in grams
   - Computes confidence score
   - Returns: `run_id`

4. **Backend optionally generates Recommendations**
   - Analyzes: "Could use Claude-3-Haiku instead"
   - Saves alternative model/region suggestions
   - Calculates potential savings

5. **Frontend detects new run** (polling or webhook)
   - Refreshes dashboard
   - Shows new run in list
   - Updates project totals

6. **User sees results**
   - Project now shows: 1 run, X kg CO₂
   - Run detail shows: emissions breakdown, confidence, etc.

### Backend Endpoints Used:
- `POST /runs/create` - Record execution
- `GET /runs/list` - Fetch all runs
- `GET /dashboard/summary` - Updated totals

### Data Shown:
- Run name, model, region
- Energy used (kWh)
- Emissions (grams)
- Confidence score
- Recommendations if available

---

## Flow 5: View Project Dashboard

**Actors**: Project owner/team member  
**Entry Point**: Dashboard home → Click project  
**Exit Point**: Detailed project analytics  
**Time**: Immediate

### Step-by-step:

1. **User clicks project in list**
   - Frontend loads project detail page

2. **Frontend fetches project data**
   - API Call: `GET /projects/{project_id}`
   - Response includes: name, description, stats

3. **Frontend fetches runs list**
   - API Call: `GET /runs/list?project_id=...`
   - Shows: paginated list of all runs
   - Each run shows: name, model, energy, emissions, timestamp

4. **Frontend fetches dashboard summary**
   - API Call: `GET /dashboard/summary?project_id=...`
   - Response includes:
     ```json
     {
       "total_runs": 658,
       "total_energy_kwh": 1234.56,
       "total_emissions_g": 19990000,
       "total_emissions_kg": 19990,
       "avg_emissions_per_run_g": 30386,
       "avg_confidence": 0.87,
       "last_run_at": "2026-01-31T22:50:00Z"
     }
     ```

5. **Frontend fetches emissions by model**
   - API Call: `GET /dashboard/emissions-by-model?project_id=...`
   - Shows: Which models use most carbon
   - Chart: Model A (8 kg), Model B (5 kg), etc.

6. **Frontend fetches emissions by region**
   - API Call: `GET /dashboard/emissions-by-region?project_id=...`
   - Shows: Which regions produce most carbon
   - Chart: US (10 kg), EU (5 kg), etc.

7. **Frontend displays everything**
   - Project header: name, created date
   - Summary cards: Total runs, Total emissions, Avg confidence
   - Charts: Emissions by model, by region
   - Runs table: sortable, filterable
   - Action buttons: Create API key, Set limits, View recommendations

### Backend Endpoints Used:
- `GET /projects/{id}` - Project details
- `GET /runs/list` - All runs
- `GET /dashboard/summary` - Summary stats
- `GET /dashboard/emissions-by-model` - Model breakdown
- `GET /dashboard/emissions-by-region` - Region breakdown

### Data Shown:
- All project stats
- Run history
- Emissions analysis
- Model performance
- Regional distribution

---

## Flow 6: Set Project Limits & Get Alerted

**Actors**: Project manager  
**Entry Point**: Project settings → Limits  
**Exit Point**: Limits configured, alerts in place  
**Time**: 2-3 minutes

### Step-by-step:

1. **User navigates to project settings**
   - Finds "Usage Limits" section

2. **User sets limits** (optional)
   - Form shows:
     - `max_emissions_kg`: Maximum carbon per month
     - `max_runs`: Maximum runs per month
     - Alert thresholds: 70%, 90%, 100%
   - Example:
     ```json
     {
       "project_id": "...",
       "limit_type": "monthly",
       "max_emissions_kg": 100,
       "max_runs": 1000,
       "alert_threshold_1": 70,
       "alert_threshold_2": 90,
       "stop_runs_on_limit": true
     }
     ```

3. **Frontend submits**
   - API Call: `PUT /limits/set`
   - Backend validates, saves limits

4. **User sees confirmation**
   - Shows: "Limits set for 100 kg/month"
   - Shows: Alert thresholds (70%, 90%, 100%)

5. **As runs accumulate, alerts trigger**
   - Run 1-700: No alert (70% of 1000 runs not reached)
   - Run 701: Alert created
     - Type: `limit_warning`
     - Severity: `warning`
     - Message: "70% of monthly run limit reached"
   - API Call: Backend creates `Alert`

6. **Frontend shows alerts**
   - Notification bell shows count
   - Alerts page lists all active alerts
   - User can: mark read, acknowledge, dismiss

7. **At 90%: Another alert**
   - Type: `limit_warning`
   - Severity: `critical`

8. **At 100%: Limit reached**
   - Type: `limit_reached`
   - If `stop_runs_on_limit=true`: New runs rejected
   - User must wait until next period or raise limit

### Backend Endpoints Used:
- `PUT /limits/set-limits` - Configure
- `GET /limits/usage` - Check current usage
- `GET /alerts/list` - All alerts
- `PUT /alerts/mark-read` - Mark as read
- `PUT /alerts/acknowledge` - Acknowledge

### Data Shown:
- Current limit values
- Current usage (% of limit)
- Progress bars
- Alert list with timestamps
- Actions: Acknowledge, dismiss

---

## Flow 7: View Recommendations

**Actors**: Project owner looking to reduce emissions  
**Entry Point**: Project → Recommendations tab  
**Exit Point**: List of improvement suggestions  
**Time**: Immediate

### Step-by-step:

1. **User clicks "Recommendations" tab**
   - Frontend loads recommendation list for project

2. **Frontend fetches recommendations**
   - API Call: `GET /recommendations/summary?project_id=...`
   - Response:
     ```json
     {
       "recommendations": [
         {
           "run_id": "...",
           "current_model": "GPT-4",
           "current_emissions_g": 40000,
           "model_recommendations": [
             {
               "model": "Claude-3-Haiku",
               "emissions_reduction_pct": 65,
               "estimated_emissions_g": 14000,
               "reason": "Lower power consumption"
             }
           ],
           "region_recommendations": [
             {
               "region": "CH",
               "emissions_reduction_pct": 45,
               "reason": "Swiss hydro power grid"
             }
           ],
           "best_emissions_saving_g": 32000,
           "best_emissions_saving_pct": 80,
           "trees_equivalent": 52
           "annual_savings_kg": 180
         }
       ],
       "total_potential_savings_kg": 1200
     }
     ```

3. **Frontend displays recommendations**
   - For each run with recommendation:
     - Current: "GPT-4 in US → 40 kg CO₂"
     - Best alternative: "Claude-3-Haiku in CH → 8 kg CO₂"
     - Savings: "32 kg (80%)"
     - Equivalent: "52 trees to offset"
   - Project total: "Could save 1,200 kg/year"

4. **User can click recommendation**
   - Shows detailed analysis
   - Model comparison table
   - Region comparison table
   - Cost trade-offs (if applicable)

### Backend Endpoints Used:
- `GET /recommendations/summary` - All recommendations
- `GET /recommendations/by-run/{run_id}` - Details for one run

### Data Shown:
- Current vs. recommended models
- Current vs. recommended regions
- Emissions reduction percentage
- Cost savings (if applicable)
- Equivalent trees to offset

---

## Flow 8: Invite Team Members

**Actors**: Organization admin  
**Entry Point**: Settings → Team Members  
**Exit Point**: Invitation sent  
**Time**: 1 minute

### Step-by-step:

1. **Admin navigates to Team Members**
   - Shows: Current members with roles
   - "Invite Member" button

2. **Admin clicks "Invite Member"**
   - Form shows: Email, Role (Admin/User/Viewer)
   - Example: `alice@allianz.com`, Role: `Admin`

3. **Frontend submits**
   - API Call: `POST /team/invite`
   - Body:
     ```json
     {
       "email": "alice@allianz.com",
       "role": "Admin"
     }
     ```

4. **Backend creates invitation**
   - Sends email with join link
   - User can click to accept and set password

5. **Frontend shows confirmation**
   - "Invitation sent to alice@allianz.com"
   - Shows pending invitations list

6. **New user receives email**
   - Clicks link → signup page
   - Joins organization automatically
   - Assigned role: Admin

### Backend Endpoints Used:
- `POST /team/invite` - Send invitation
- `GET /team/members` - List current members
- `PUT /team/update-role` - Change role after joining

---

## Flow 9: Export Emissions Report

**Actors**: Sustainability manager  
**Entry Point**: Project → "Export Report"  
**Exit Point**: CSV/PDF download  
**Time**: 30 seconds

### Step-by-step:

1. **User clicks "Export Report"**
   - Modal shows: Date range, format (CSV or PDF), include what

2. **User selects:**
   - Date range: "Last 30 days"
   - Format: "CSV"
   - Include: Runs, Emissions, Recommendations

3. **Frontend submits**
   - API Call: `POST /emissions/export`
   - Body:
     ```json
     {
       "project_id": "...",
       "start_date": "2026-01-01",
       "end_date": "2026-01-31",
       "format": "csv",
       "include": ["runs", "emissions", "recommendations"]
     }
     ```

4. **Backend generates file**
   - Queries all matching data
   - Formats as CSV
   - Returns download link

5. **Frontend triggers download**
   - File: `project_name_emissions_2026-01.csv`
   - Contains: Run name, model, region, emissions, confidence, recommendations

### Backend Endpoints Used:
- `POST /emissions/export` - Generate export

### Data Exported:
- Run details
- Emissions breakdown
- Recommendations
- Aggregated summaries

---

## Flow 10: View Benchmarks (Model Comparison)

**Actors**: Data analyst comparing models  
**Entry Point**: Main menu → Benchmarks  
**Exit Point**: Model comparison table  
**Time**: Immediate

### Step-by-step:

1. **User clicks Benchmarks**
   - Frontend loads benchmark page

2. **Frontend fetches all benchmarks**
   - API Call: `GET /benchmarks/list`
   - Response includes: All models with stats

3. **Frontend displays comparison table**
   - Columns: Model, Provider, Power (W), Efficiency, Cost/1k tokens, Speed
   - Rows: GPT-4, Claude-3-Opus, Gemini-Ultra, etc.
   - Sortable by any column

4. **User can click model**
   - Shows detailed specs
   - Carbon intensity (regional breakdown)
   - Best practices for using efficiently

5. **User can view carbon map**
   - API Call: `GET /benchmarks/carbon-intensity`
   - Shows: All regions with g/kWh
   - Color-coded: Green (low) to red (high)
   - Helps choose regions for lowest impact

### Backend Endpoints Used:
- `GET /benchmarks/list` - All models
- `GET /benchmarks/get/{model_id}` - Details
- `GET /benchmarks/carbon-intensity` - Regions + zones

### Data Shown:
- Model performance specs
- Carbon efficiency ratings
- Regional carbon intensity
- Recommended low-carbon alternatives

---

## User Roles & Permissions

### Admin
- Create projects
- Create API keys
- Set limits and alerts
- Invite team members
- Export reports
- View all data in organization

### User (default)
- Create projects (owns them)
- Generate API keys
- View own projects + shared projects
- View recommendations
- Export reports

### Viewer (read-only)
- View projects
- View runs and emissions
- View recommendations
- Cannot create or modify anything

---

## Session & Auth Flow

1. **User logs in**
   - `POST /auth/login` → Returns `access_token` (30 min) + `refresh_token`

2. **Frontend stores tokens**
   - `localStorage.setItem('access_token', token)`
   - Sets default auth header: `Authorization: Bearer {token}`

3. **Token expires**
   - Try to make request → 401 Unauthorized
   - Frontend calls: `POST /auth/refresh`
   - Gets new `access_token`
   - Retries original request

4. **User logs out**
   - `POST /auth/logout`
   - Frontend clears localStorage
   - Redirects to login

5. **User clicks "Remember me"**
   - Uses `refresh_token` (longer expiration)
   - Can stay logged in for days without re-entering password

---

## Error Handling During Flows

**Network error**
- Show: "Unable to connect to server. Check your internet."
- Retry button

**Validation error** (e.g., invalid email)
- Show: Field-level error messages
- Example: "Email must be valid"

**Auth error** (e.g., wrong password)
- Show: "Invalid email or password"
- Don't reveal which is wrong (security)

**Rate limiting** (too many requests)
- Show: "Too many requests. Please wait X seconds."

**Server error** (500)
- Show: "Server error. Our team has been notified."
- Log error ID for support

**Permission error** (403)
- Show: "You don't have permission to do this"

---

## Key Design Patterns

**Pagination**
- `/runs/list?page=1&page_size=50`
- Response includes: `total_count`, `page`, `page_size`

**Filtering**
- `/runs/list?model=GPT-4&region=US&start_date=2026-01-01`
- Backend filters on server side

**Sorting**
- `/runs/list?sort_by=emissions&order=desc`
- Backend returns sorted results

**Real-time updates**
- Frontend polls: `GET /dashboard/summary` every 10 seconds
- OR uses WebSocket (if implemented)
- Shows: "Updated 2 minutes ago"

**Optimistic updates**
- User creates project → Show in UI immediately
- Submit to backend
- If fails: Undo and show error

---

## Summary

These flows map real user behaviors to backend endpoints. Frontend developers should use this to:

1. Plan page structure
2. Identify which endpoints to call when
3. Understand data dependencies
4. Handle states: loading, empty, error, success

All flows assume backend is running and authenticated.

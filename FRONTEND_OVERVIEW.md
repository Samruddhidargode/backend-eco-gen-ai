# Frontend Overview - ECO GEN AI Carbon Platform

**Status**: Documentation-only. No code changes.  
**Last Updated**: January 31, 2026  
**Audience**: Frontend engineers building the Next.js application

---

## What This Backend Does

The backend is a **carbon tracking system** for AI workloads. It tracks:

1. **Runs** - Individual AI computations (e.g., GPT-4 inference)
2. **Emissions** - Carbon footprint + energy consumption per run
3. **Projects** - Containers for organizing runs by team/product
4. **Alerts** - Notifications when projects hit carbon limits
5. **Recommendations** - Suggestions to reduce emissions (switch models, regions, etc.)

The backend **does NOT calculate emissions** – it accepts computed values from SDKs and stores them.

---

## The Frontend Must NOT Do

❌ Calculate carbon emissions  
❌ Estimate energy consumption  
❌ Compare model efficiencies (use `/v1/benchmarks` endpoint instead)  
❌ Validate API keys (backend validates via `X-API-Key` header)  
❌ Generate recommendations (use `/v1/recommendations` endpoint instead)  
❌ Hash passwords (JWT token provided by backend after login)  
❌ Implement auth logic beyond token storage/refresh  

The backend owns all business logic. Frontend only displays it.

---

## High-Level Architecture

```
User Login
    ↓
Obtain JWT Token (stored in localStorage)
    ↓
Create/View Projects
    ↓
Generate Project API Key
    ↓
View Runs & Emissions (with API key header)
    ↓
View Alerts & Recommendations
    ↓
Export Reports
```

---

## Base API Configuration

**Base URL**: `http://localhost:8000`  
**Environment Variable**: `NEXT_PUBLIC_API_URL` (set in `.env.local`)

### Example Configuration

```typescript
// .env.local
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## Authentication Methods

### 1. **JWT (Bearer Token)**
Used for user-specific endpoints (projects, organizations, alerts, recommendations)

```typescript
// Header format
Authorization: Bearer <access_token>

// Token obtained from /v1/auth/login
// Expires in 30 minutes
// Refresh using /v1/auth/refresh
```

### 2. **API Key (Project-Scoped)**
Used for project-specific resources (runs, emissions, usage, limits)

```typescript
// Header format
X-API-Key: sk_live_xxxxxxxxxxxx

// Key obtained from /v1/projects/{project_id}/keys
// Full key shown only once during creation
// Store securely in localStorage or secure storage
```

---

## Error Handling Expectations

### Standard HTTP Status Codes

| Code | Meaning | Typical Action |
|------|---------|---|
| `200` | Success | Use response data |
| `201` | Created | Redirect to detail view |
| `204` | No Content | Request succeeded, no body |
| `400` | Bad Request | Display error message from `detail` field |
| `401` | Unauthorized | Clear token, redirect to login |
| `403` | Forbidden | Show "access denied" message |
| `404` | Not Found | Show "not found" message |
| `409` | Conflict | Resource exists, prompt user |
| `500` | Server Error | Display "please try again" message |

### Error Response Format

```json
{
  "detail": "User with this email already exists"
}
```

Always extract the `detail` field and show to user.

---

## Frontend Responsibilities

✅ Display data from backend endpoints  
✅ Collect user input (forms, filters, etc.)  
✅ Route between pages/views  
✅ Manage UI state (loading, errors, success messages)  
✅ Store JWT token in localStorage  
✅ Store API keys in secure storage  
✅ Refresh JWT token on 401 errors  
✅ Display charts/graphs using data from backend  

---

## Key Concepts for Frontend

### Organizations
Groups of users and projects. Each user belongs to one organization.

### Projects
Containers for AI runs. Each project has:
- Name, description, business unit
- Carbon tracking zone (e.g., "DE", "US", "GB")
- Associated runs and emissions
- Team members with roles
- Usage limits and alerts

### Runs
Individual AI computations. Each run has:
- Name, start/end time, status
- Associated emissions (CPU, GPU, RAM)
- Metadata (model name, tokens, region, etc.)

### Emissions
Computed carbon footprint for a run. Includes:
- Energy consumption (kWh) by component
- Carbon emissions (grams) by component
- Confidence scores

### API Keys
Project-specific credentials for programmatic access to project data.
- Full key shown only once during creation
- Prefixed with `sk_live_` or `sk_test_`
- Cannot be recovered if lost

### Alerts
Notifications triggered by limit breaches or high emissions.
- Types: limit_warning, limit_reached, high_emissions
- Severity: info, warning, critical
- Can be marked as read/acknowledged

### Recommendations
AI-generated suggestions to reduce emissions.
- Model recommendations (switch to Claude-3-Haiku instead of GPT-4)
- Region recommendations (switch to Swiss hydro power)
- Combined recommendations (model + region)

---

## Response Data Ownership

Frontend receives data; **frontend displays it as-is**. Do not:
- Recalculate totals
- Modify values
- Reformat without backend guidance
- Make assumptions about missing fields

If data is missing, it's a backend issue, not frontend.

---

## Session Lifecycle

1. **User logs in** → GET JWT token + refresh token
2. **Token stored** → localStorage['token']
3. **API requests** → Include `Authorization: Bearer <token>` header
4. **Token expires** → Request returns 401
5. **Auto-refresh** → Use refresh token to get new access token
6. **Still invalid?** → Redirect to login, clear storage
7. **User logs out** → Clear localStorage

---

## Environment Setup

### Required

```bash
# Install dependencies
pnpm install

# Set API URL
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local

# Start dev server
pnpm dev
```

### Expected Behavior

- Frontend at `http://localhost:3000`
- Backend at `http://localhost:8000`
- CORS enabled (backend allows frontend origin)
- Network requests should work across origins

If you see CORS errors, check:
1. Backend is running
2. `NEXT_PUBLIC_API_URL` is correct
3. Backend CORS configuration includes frontend URL

---

## Success Criteria for Integration

✅ User can login and see dashboard  
✅ Project data loads from `/v1/projects`  
✅ Runs and emissions display correctly  
✅ Alerts and recommendations load  
✅ API key generation works  
✅ Token refresh happens automatically  
✅ 401 errors redirect to login  
✅ Charts render with backend data  

---

## Common Pitfalls to Avoid

❌ Hardcoding API URL (use env variable)  
❌ Making calculations (let backend do it)  
❌ Storing raw passwords (use JWT tokens only)  
❌ Assuming fields exist (check for null/undefined)  
❌ Not handling 401 errors (implement auto-redirect)  
❌ Forgetting X-API-Key header for project-scoped endpoints  
❌ Reusing API keys across multiple clients  

---

## Next Steps

1. Read `API_CONTRACT.md` for endpoint details
2. Read `DATA_MODELS.md` for entity structure
3. Read `USER_FLOWS.md` for page navigation logic
4. Read `NON_GOALS.md` to understand boundaries

Start with authentication → Projects → Dashboard.

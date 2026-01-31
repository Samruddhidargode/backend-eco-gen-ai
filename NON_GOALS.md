# Non-Goals & Boundaries - ECO GEN AI Frontend

**Status**: Documentation-only (no code changes)  
**Purpose**: Explicitly define what frontend must NOT do

This document prevents frontend hallucinations by being clear about scope boundaries.

---

## 1. Calculations & Business Logic - BACKEND ONLY

### ❌ Frontend must NOT:
- Calculate carbon emissions from tokens/energy
- Convert units (kWh to grams, or vice versa)
- Aggregate totals across multiple runs
- Apply carbon intensity factors
- Estimate confidence scores
- Compute recommended alternatives

### ✅ Backend does this:
- All emissions math happens in backend
- Frontend displays the results as-is
- If emissions look wrong → it's a backend bug

### Example:

```javascript
// ❌ WRONG - Frontend calculating emissions
const emissions_g = input_tokens * 0.015 + output_tokens * 0.03;

// ✅ CORRECT - Backend already calculated
const emissions_g = run.emissions_total_g;  // Just display it
```

---

## 2. Authentication - Use JWT Tokens Only

### ❌ Frontend must NOT:
- Store passwords locally
- Validate passwords client-side
- Implement custom session management
- Create JWTs manually
- Manage password hashing

### ✅ Frontend does this:
- Call `POST /auth/login` with email + password
- Store `access_token` from response
- Use token in `Authorization: Bearer` header
- Handle token refresh on 401 response
- Clear token on logout

### ❌ Frontend must NOT call directly:
- Password validation endpoints
- Session verification endpoints
- Internal auth debugging endpoints

---

## 3. Database Operations - API Gateway Only

### ❌ Frontend must NOT:
- Query database directly (SQL)
- Access database connection strings
- Read/write to database files
- Access environment variables with secrets
- Bypass API endpoints

### ✅ Frontend must:
- Call REST API endpoints only
- Assume backend enforces all rules
- Trust that backend validates all data

### Exception:
- localStorage for auth tokens (browser-allowed storage)
- sessionStorage for temporary data
- IndexedDB for offline caching (if needed)

---

## 4. Data Modifications - Allowed Only via Explicit Endpoints

### ❌ Frontend must NOT modify:
- Run data after it's created
- Emission calculations
- User password directly (use `/auth/change-password` endpoint)
- Organization data directly
- Project ownership

### ✅ Frontend may modify via endpoints:
- `PUT /projects/update` - Update project details (name, description)
- `PUT /api-keys/rotate` - Rotate API key
- `PUT /alerts/acknowledge` - Mark alert as read
- `PUT /limits/set-limits` - Update project limits
- `PUT /team/update-role` - Change team member role

### ❌ Frontend must NOT:
- Create admin users
- Create test data directly
- Bulk import data without backend validation
- Modify historical runs (immutable)

---

## 5. Permissions & Access Control - Backend Enforced

### ❌ Frontend must NOT:
- Decide who can see what
- Check user role in frontend and hide UI
- Assume current user has access (trust backend)
- Implement permission logic

### ✅ Frontend must:
- Call backend endpoints
- Backend returns 403 if not allowed
- Show error: "You don't have permission"
- Never show "access denied" UI before trying (too much frontend logic)

### Example:

```javascript
// ❌ WRONG - Frontend enforcing permissions
if (user.role === 'admin') {
  return <DeleteProjectButton />;
}

// ✅ CORRECT - Let backend enforce
<DeleteProjectButton onClick={deleteProject} />
// Backend will return 403 if not allowed
```

---

## 6. Data Validation - Light Frontend, Strict Backend

### ✅ Frontend may validate (for UX):
- Email format (basic regex)
- Required fields not empty
- Password strength (visual indicator only)
- Number ranges (is X between min/max)

### ❌ Frontend must NOT assume valid:
- Email is unique (backend checks)
- Password meets security requirements (backend enforces)
- Project name doesn't contain invalid characters
- API key format is correct
- Entity IDs exist and are owned by user

### Example:

```javascript
// ✅ OK - Frontend shows error before sending
if (!email.match(/@/)) {
  return "Email must contain @";
}

// ✅ OK - Backend validates and returns error
const response = await fetch('/auth/signup', { body });
// Backend: "Email already registered"
```

---

## 7. Calculations & Estimates - Display Backend Data Only

### ❌ Frontend must NOT estimate:
- Annual emissions (use backend's `annual_emissions_kg`)
- Cost savings (backend calculates)
- Trees equivalent (backend calculates)
- Confidence scores (backend calculates)
- Model comparison (use benchmarks API)

### ✅ Frontend must:
- Display what backend provides
- Show raw data as-is
- Add visual formatting/units only

### Example:

```javascript
// ❌ WRONG - Frontend calculating annual savings
const annualSavings = monthlySavings * 12;

// ✅ CORRECT - Backend calculated it
const annualSavings = recommendation.annual_savings_kg;
```

---

## 8. Business Rules - Backend Enforces

### ❌ Frontend must NOT:
- Reject runs if limit reached (let backend do it)
- Calculate if user should see certain features
- Determine pricing tier
- Enforce monthly period boundaries
- Apply discount logic

### ✅ Frontend must:
- Show "Feature not available" if backend returns 403
- Display warnings from backend (e.g., "90% of limit")
- Let backend reject invalid requests

### Example:

```javascript
// ❌ WRONG - Frontend checking if runs exceed limit
if (currentRuns > limit) {
  return "Cannot create run";
}

// ✅ CORRECT - Backend rejects
await fetch('/runs/create', body);
// Backend: 400 "Project has reached run limit"
```

---

## 9. Multi-Organization Support - Not in MVP

### ❌ Frontend must NOT:
- Support switching between organizations
- Show list of organizations to join
- Implement organization selection in navigation
- Build multi-org admin dashboard

### ✅ Frontend scope (MVP):
- Single organization per user
- All data belongs to current org
- Team members are all in same org

### Later (V2):
- Multi-org support can be added
- Requires backend role model expansion
- Requires new endpoints for org switching

---

## 10. Custom Integrations - Backend API Keys Only

### ❌ Frontend must NOT:
- Embed third-party APIs (Stripe, Twilio, etc.)
- Implement payment processing
- Call external APIs directly
- Store integration credentials

### ✅ Frontend must:
- Let backend handle all integrations
- Backend provides webhooks/callbacks
- Frontend reacts to backend events

### Example:

```javascript
// ❌ WRONG - Frontend calling Stripe
const stripe = require('stripe')(process.env.STRIPE_KEY);

// ✅ CORRECT - Call backend endpoint
await fetch('/api/billing/create-invoice', body);
// Backend handles Stripe internally
```

---

## 11. Real-time Features - Polling Only (No WebSocket)

### ❌ Frontend must NOT implement:
- WebSocket connections
- Server-sent events (SSE)
- Pub/sub systems
- Real-time synchronization

### ✅ Frontend may use:
- Polling: `setInterval(() => fetch('/dashboard/summary'), 10000)`
- Refresh button: User manually clicks
- Initial load + user actions
- Show "Updated X minutes ago" timestamp

### Rationale:
- Polling is simpler, more compatible
- WebSocket support can be added later
- Backend can switch to WebSocket without frontend knowing

---

## 12. Offline Support - Not in Scope

### ❌ Frontend must NOT:
- Work offline
- Queue requests for later
- Sync to local database
- Cache responses for offline use

### ✅ Frontend must:
- Show error if network is down
- Prompt user to refresh when connection restores
- Clear data if user force-closes app

### Later (V2):
- ServiceWorker can cache read-only data
- Offline editing can queue requests
- Requires careful conflict resolution

---

## 13. Admin Dashboard - Not in Frontend Scope

### ❌ Frontend must NOT build:
- Admin user management (create/delete users)
- Database browser
- Server monitoring
- Log viewer
- System configuration

### ✅ Frontend is for:
- End users (project owners, team members)
- Manage own projects, API keys, team
- View own organization data

### Later:
- Admin panel can be separate Next.js app
- Separate authentication realm
- Different permissions model

---

## 14. AI/ML Features - Not in Frontend

### ❌ Frontend must NOT:
- Train models
- Run inference
- Generate recommendations locally
- Calculate carbon intensity factors
- Make optimization decisions

### ✅ Backend provides:
- All AI-generated insights
- Recommendations endpoint
- Benchmarks API
- Carbon intensity lookup

### Frontend displays what backend computed.

---

## 15. Notifications & Alerts - Polling Only

### ❌ Frontend must NOT:
- Push notifications to user device
- Send emails
- SMS alerts
- Desktop notifications (initially)

### ✅ Frontend must:
- Poll alerts endpoint: `GET /alerts/list`
- Show count in notification bell
- Mark as read: `PUT /alerts/mark-read`
- User can dismiss in-app

### Later (V2):
- Backend can send emails
- Push notifications via service worker

---

## 16. File Uploads - Backend Handling Required

### ❌ Frontend must NOT:
- Store files in localStorage/IndexedDB
- Upload files to S3/CDN directly
- Process files (resize, compress)

### ✅ Frontend must:
- Send file to backend API endpoint
- Backend handles storage
- Frontend receives URL to display

### Example:

```javascript
// ✅ CORRECT - Backend handles upload
const formData = new FormData();
formData.append('file', file);
await fetch('/projects/upload-logo', { body: formData });
```

---

## 17. Localization (i18n) - Not in MVP

### ❌ Frontend must NOT:
- Translate UI to multiple languages
- Support RTL layouts
- Use timezone-specific formatting

### ✅ Frontend scope (MVP):
- English only
- UTC timestamps
- Metric units only (kg, kWh)

### Later (V2):
- Add i18n library (next-i18n)
- Support multiple languages
- Regional number formatting

---

## 18. Analytics & Tracking - Backend Only

### ❌ Frontend must NOT:
- Send data to Google Analytics
- Track user behavior
- Send events to third-party services
- Embed tracking pixels

### ✅ Backend handles:
- Access logs
- API usage metrics
- Audit trails

### Later:
- If needed, backend sends to analytics service
- Frontend only calls backend APIs (that may log internally)

---

## 19. Dark Mode / UI Themes - Not in MVP

### ❌ Frontend must NOT:
- Implement dark mode theme
- Support user theme preferences
- Store theme in database

### ✅ Frontend scope (MVP):
- Single light theme
- Fixed colors
- Consistent with design system

### Later (V2):
- Add dark mode toggle
- Store preference in localStorage/database

---

## 20. Mobile App - Not in Scope

### ❌ Frontend must NOT:
- Optimize for mobile
- Build native app
- Support touch gestures
- Mobile-first design

### ✅ Frontend is:
- Desktop web app (Next.js)
- Responsive (works on tablet)
- Desktop-first design

### Later:
- Mobile app can be separate React Native app
- Calls same backend API

---

## Summary: Frontend Responsibilities

✅ **Frontend DOES:**
- Build beautiful, responsive UI
- Collect user input
- Call backend APIs
- Display backend data
- Handle basic client-side validation (UX)
- Manage user session (tokens)
- Show loading/error states
- Format data for display

❌ **Frontend DOES NOT:**
- Calculate emissions
- Validate business rules
- Enforce permissions
- Connect to databases
- Store sensitive data
- Implement custom auth
- Generate AI insights
- Process files
- Send notifications
- Support multi-language

---

## Testing Frontend Without Backend

Frontend devs can mock the API:

```javascript
// Mock endpoint responses
const mockRun = {
  id: "...",
  name: "GPT-4 Test",
  emissions_total_g: 30000,
  confidence_score: 0.87
};

// Test: Does UI display emissions correctly?
render(<RunDetail run={mockRun} />);
expect(screen.getByText('30 kg CO₂')).toBeInTheDocument();
```

Use mock data that matches `API_CONTRACT.md` schemas.

---

## When in Doubt: Ask Backend

If unsure whether frontend should do something:

1. **Is it a calculation?** → Backend
2. **Is it a business rule?** → Backend
3. **Is it user data?** → Backend (frontend displays)
4. **Is it UI formatting?** → Frontend

**Rule of thumb**: If it requires knowing the domain (carbon, emissions, models, regions) → Ask backend.

---

## Performance Notes

### ✅ OK for Frontend:
- Pagination (load 50 runs, show 1-25)
- Filtering client-side (after API returns all data)
- Sorting by clicking column header
- Debouncing search input

### ❌ Must be Backend:
- Filtering before API call (let backend filter)
- Aggregating across many pages
- Computing statistics
- Generating summaries

---

## Security Notes

### ✅ OK in Frontend Code:
- API endpoint URLs
- Validation rules
- UI configuration
- Public API keys (if any)

### ❌ NEVER in Frontend Code:
- Database credentials
- JWT signing secrets
- API rate-limit keys
- Admin API keys
- Private API keys
- Encryption keys

All secrets in `.env` (backend), never in `.env.local` (frontend).

---

## Debugging & Support

If frontend has issues:

1. **Check API_CONTRACT.md** - Is endpoint correct?
2. **Check response status** - Is 200 or error code?
3. **Check backend logs** - What does server say?
4. **Test with curl** - Can you hit endpoint directly?
5. **Check network tab** - What's being sent/received?

**Never** assume frontend is wrong. Always verify backend working first.

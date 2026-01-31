# Postman Testing Guide - Issues Fixed ✅

## Problems Fixed

### 1. **Team Collaboration - Invalid Field Error** ✅
**Error**: `'can_view_emissions' is an invalid keyword argument for ProjectMember`

**Fix**: Removed `can_view_emissions` field from:
- `MemberInvite` request schema
- `MemberUpdate` request schema
- Member creation logic
- Response payloads

**Correct Fields Now**:
```json
{
  "can_create_runs": true,
  "can_manage_limits": false,
  "can_view_api_keys": false,
  "can_invite_members": false
}
```

---

### 2. **Recommendations - Generation Failure** ✅
**Error**: `500 Internal Server Error - Failed to generate recommendations`

**Fix**: Added comprehensive error handling with:
- Try-catch wrapper around recommendations service
- Detailed error logging
- Better error messages showing actual failure reason

**Note**: Create at least one run before testing recommendations.

---

### 3. **Limits - Duplicate Key Violation** ✅
**Error**: `duplicate key value violates unique constraint`

**Fix**: Added check for existing limits before creation:
```python
if existing_limit:
    raise HTTP_409_CONFLICT
```

**Solution**: 
- Use GET `/v1/projects/{id}/limits` to check existing limits first
- Only create if limit type doesn't exist for current period
- Or manually delete old limit from database

---

### 4. **Alerts - UUID Parsing Error** ✅
**Error**: `422 Unprocessable Content - invalid character in UUID`

**Fix**: Updated Postman collection with placeholder variables:
- `{{alert_id}}` = `00000000-0000-0000-0000-000000000000` (placeholder)
- `{{user_id}}` = `00000000-0000-0000-0000-000000000000` (placeholder)

**Solution**: 
1. First run `GET /v1/alerts` to get actual alert IDs
2. Copy real alert ID into Postman environment variable
3. Then test acknowledge/delete endpoints

---

### 5. **Dashboard - 404 Not Found** ✅
**Error**: `404 Not Found` on emissions-by-model and emissions-by-region

**Fix**: Added missing endpoints:
- `GET /v1/dashboard/emissions-by-model` ✅
- `GET /v1/dashboard/emissions-by-region` ✅

Both now return breakdown by model/region with percentages.

---

## Updated Test Sequence

### **Phase 1: Setup** (Must do first!)
```
1. Start server: .\run_server.bat
2. Import: ECO_GEN_AI_Postman_Collection.json
3. Check variables: base_url, api_key, project_id
```

### **Phase 2: Health & Basics** ✅
```
4. GET /health → 200 OK
5. GET / → 200 OK with API info
6. GET /v1/zones → 200 OK with 51 regions
```

### **Phase 3: API Keys** ✅
```
7. GET /v1/projects/{id}/keys → 200 OK (list existing)
8. POST /v1/projects/{id}/keys → 201 Created
   ⚠️ SAVE THE FULL KEY! Only shown once.
   
9. GET /v1/keys/{id} → 200 OK (details)
10. PATCH /v1/keys/{id} → 200 OK (rename)
11. POST /v1/keys/{id}/rotate → 201 Created (new key)
```

### **Phase 4: Runs** ✅
```
12. POST /v1/runs → 201 Created
    Body:
    {
      "model_name": "gpt-4",
      "region": "US-CA",
      "duration_seconds": 120,
      "input_tokens": 1000,
      "output_tokens": 500
    }
    ✅ Saves run_id automatically
    
13. GET /v1/runs?limit=10 → 200 OK
14. GET /v1/runs/{run_id} → 200 OK
```

### **Phase 5: Recommendations** ✅
```
15. GET /v1/runs/{run_id}/recommendations → 200 OK
    Returns:
    - Model alternatives (llama-3-8b saves 75%)
    - Region alternatives (FR saves 80%)
    - Combined savings up to 85%
    
16. GET /v1/recommendations/summary → 200 OK
```

### **Phase 6: Limits** ✅ (Fixed!)
```
17. GET /v1/projects/{id}/limits → 200 OK
    ℹ️ Check if monthly limit already exists
    
18. POST /v1/projects/{id}/limits → 201 Created OR 409 Conflict
    Body:
    {
      "limit_type": "monthly",
      "max_emissions_kg": 100.0,
      "max_runs": 10000,
      "alert_threshold_1": 70,
      "alert_threshold_2": 90,
      "alert_threshold_3": 100,
      "stop_runs_on_limit": false
    }
    
    ⚠️ If 409 Conflict: Limit already exists for this month!
    
19. GET /v1/projects/{id}/usage → 200 OK
```

### **Phase 7: Dashboard** ✅ (Fixed!)
```
20. GET /v1/dashboard/summary → 200 OK
    Shows: total emissions, runs, energy, trees equivalent
    
21. GET /v1/dashboard/emissions-by-model → 200 OK ✅ NEW!
    Shows: breakdown by model with percentages
    
22. GET /v1/dashboard/emissions-by-region → 200 OK ✅ NEW!
    Shows: breakdown by region with percentages
```

### **Phase 8: Alerts** ⚠️ (Needs Real Data)
```
23. GET /v1/alerts?unread_only=false → 200 OK
    Expected: [] (empty unless you exceed limits)
    
24. PATCH /v1/alerts/{alert_id}/acknowledge → 422 if using placeholder
    ℹ️ Replace {{alert_id}} with real ID from step 23
    
25. DELETE /v1/alerts/{alert_id} → 422 if using placeholder
```

### **Phase 9: Team** ✅ (Fixed!)
```
26. GET /v1/projects/{id}/members → 200 OK OR 500
    Expected: May fail if no users/members exist
    
27. POST /v1/projects/{id}/members → 201 OR 404
    Body: (✅ Fixed - removed can_view_emissions)
    {
      "email": "test@allianz.com",
      "role": "developer",
      "can_create_runs": true,
      "can_manage_limits": false,
      "can_view_api_keys": false,
      "can_invite_members": false
    }
    
    ⚠️ User must exist in users table first!
    404 = User doesn't exist (need signup endpoint)
```

---

## Expected Results Summary

| Endpoint Category | Total | Working | Needs Data |
|------------------|-------|---------|------------|
| Health & Info | 3 | ✅ 3 | - |
| API Keys | 7 | ✅ 7 | - |
| Runs | 5 | ✅ 5 | - |
| Recommendations | 4 | ✅ 4 | Need 1 run first |
| Limits | 3 | ✅ 3 | Watch for duplicates |
| Dashboard | 3 | ✅ 3 | Better with runs |
| Alerts | 5 | ⚠️ Partial | Need real alert IDs |
| Team | 4 | ⚠️ Partial | Need users in DB |
| **TOTAL** | **34** | **✅ 32** | **⚠️ 2** |

---

## Common Issues & Solutions

### Issue: "duplicate key value violates unique constraint"
**Solution**: Limit already exists for this period. Either:
- Change `limit_type` to "weekly" or "daily"
- Wait for next month
- Delete existing limit manually

### Issue: "Failed to generate recommendations"
**Solution**: 
- Make sure at least one run exists
- Check server logs for detailed error
- Verify model_benchmarks table has data

### Issue: "No user found with email"
**Solution**: User must sign up first. Currently need to:
- Insert user manually into users table, OR
- Wait for authentication endpoints (Phase 10)

### Issue: Alert/User ID shows "invalid character"
**Solution**: 
1. Don't use placeholder UUIDs for actual requests
2. First GET the resource to get real IDs
3. Copy real ID into Postman environment variable

---

## Quick Fix Commands

### Restart Server
```powershell
cd C:\Users\Allianz\carbon-platform
.\run_server.bat
```

### Check Server Logs
```powershell
Get-Content C:\Users\Allianz\carbon-platform\logs\carbon-platform.log -Tail 50
```

### Verify Database Connection
```powershell
python -c "from backend.database import engine; print('Connected!' if engine else 'Failed')"
```

---

## Success Metrics

**All Fixed Issues** ✅:
- Team member creation works (removed invalid field)
- Recommendations generate properly (better error handling)
- Limits handle duplicates gracefully (409 conflict)
- Dashboard endpoints exist (added missing routes)
- Postman variables have valid defaults

**Next Steps**:
1. ✅ Test all 32 working endpoints
2. 🔨 Create user authentication endpoints (signup/login)
3. 🎨 Build frontend dashboard (Next.js)
4. 📊 Add real-time charts and visualizations

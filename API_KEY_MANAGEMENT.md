# API Key Management

Complete API key lifecycle management for the ECO GEN AI Carbon Platform.

## Features

✅ **Create API Keys** - Generate secure keys with SHA-256 hashing
✅ **List Keys** - View all keys with filtering (active/inactive)
✅ **Update Keys** - Rename or activate/deactivate keys
✅ **Delete Keys** - Permanently remove keys
✅ **Rotate Keys** - Generate new key and deactivate old one
✅ **Usage Stats** - View project-wide usage for context

## Security Features

- 🔒 **SHA-256 Hashing** - Full keys never stored in database
- 🔑 **One-time Display** - Full key only shown during creation/rotation
- 🔐 **Key Prefix Display** - Only first 15 chars shown for reference
- ⚠️ **Secure Generation** - 256-bit entropy using `secrets.token_urlsafe()`

## API Endpoints

### 1. Create API Key
```bash
POST /v1/projects/{project_id}/keys
Authorization: Bearer <existing_key>

{
  "name": "Production Server",
  "description": "Main production API key"
}
```

**Response** (201):
```json
{
  "id": "uuid",
  "project_id": "uuid",
  "name": "Production Server",
  "key_prefix": "sk_live_abc123...",
  "is_active": true,
  "created_at": "2026-01-30T19:00:00Z",
  "last_used_at": null,
  "key": "sk_live_abc123xyz789...",
  "warning": "Save this key now. You won't be able to see it again!"
}
```

⚠️ **Important**: The `key` field is only returned during creation. Store it securely!

---

### 2. List API Keys
```bash
GET /v1/projects/{project_id}/keys?include_inactive=false
Authorization: Bearer <key>
```

**Response** (200):
```json
[
  {
    "id": "uuid",
    "project_id": "uuid",
    "name": "Production Server",
    "key_prefix": "sk_live_abc...",
    "is_active": true,
    "created_at": "2026-01-30T19:00:00Z",
    "last_used_at": "2026-01-30T20:15:00Z"
  }
]
```

---

### 3. Get Key Details
```bash
GET /v1/keys/{key_id}
Authorization: Bearer <key>
```

---

### 4. Update API Key
```bash
PATCH /v1/keys/{key_id}
Authorization: Bearer <key>

{
  "name": "Production Server (Updated)",
  "is_active": false
}
```

**Use Cases**:
- Rename keys for better organization
- Deactivate compromised keys immediately
- Temporarily disable keys without deletion

---

### 5. Rotate API Key
```bash
POST /v1/keys/{key_id}/rotate
Authorization: Bearer <key>
```

**Response** (201):
```json
{
  "id": "new_uuid",
  "name": "Production Server (Rotated)",
  "key": "sk_live_new_key...",
  "warning": "Save this key now!"
}
```

**What happens**:
1. Old key is deactivated (not deleted)
2. New key is generated and returned
3. Old key kept for audit trail

---

### 6. Delete API Key
```bash
DELETE /v1/keys/{key_id}
Authorization: Bearer <key>
```

⚠️ **Warning**: Permanent deletion. Consider deactivating instead.

---

### 7. Get Usage Statistics
```bash
GET /v1/keys/{key_id}/usage
Authorization: Bearer <key>
```

**Response**:
```json
{
  "key_id": "uuid",
  "key_name": "Production Server",
  "key_prefix": "sk_live_abc...",
  "is_active": true,
  "created_at": "2026-01-30T19:00:00Z",
  "last_used_at": "2026-01-30T20:15:00Z",
  "project_stats": {
    "total_runs": 1523,
    "total_emissions_grams": 45678.9,
    "note": "Project-wide statistics"
  }
}
```

---

## Best Practices

### 1. Key Rotation Schedule
```
✅ Rotate keys every 90 days
✅ Rotate immediately if compromised
✅ Keep old keys deactivated for audit
```

### 2. Key Naming Convention
```
Production Server
Development - Local
CI/CD Pipeline
Staging Environment
Data Science Team
```

### 3. Emergency Response
If a key is compromised:
```bash
# Option 1: Immediate deactivation
PATCH /v1/keys/{key_id} {"is_active": false}

# Option 2: Rotate (deactivates old, generates new)
POST /v1/keys/{key_id}/rotate

# Option 3: Delete (permanent)
DELETE /v1/keys/{key_id}
```

---

## Example: Full Key Lifecycle

```python
import requests

BASE = "http://localhost:8000"
PROJECT_ID = "your-project-id"
ADMIN_KEY = "your-admin-key"

headers = {"Authorization": f"Bearer {ADMIN_KEY}"}

# 1. Create new key
response = requests.post(
    f"{BASE}/v1/projects/{PROJECT_ID}/keys",
    json={"name": "New Service"},
    headers=headers
)
new_key = response.json()['key']
print(f"New key: {new_key}")
# Store this securely!

# 2. Use the key
new_headers = {"Authorization": f"Bearer {new_key}"}
requests.post(f"{BASE}/v1/runs", json={...}, headers=new_headers)

# 3. Monitor usage
usage = requests.get(
    f"{BASE}/v1/keys/{new_key['id']}/usage",
    headers=headers
).json()
print(f"Total runs: {usage['project_stats']['total_runs']}")

# 4. Rotate after 90 days
rotated = requests.post(
    f"{BASE}/v1/keys/{new_key['id']}/rotate",
    headers=headers
).json()
new_key = rotated['key']
# Update your service with new_key

# 5. Eventually delete old inactive keys
requests.delete(
    f"{BASE}/v1/keys/{old_key_id}",
    headers=headers
)
```

---

## Implementation Status

| Feature | Status | Endpoint |
|---------|--------|----------|
| Create Key | ✅ | POST /v1/projects/{id}/keys |
| List Keys | ✅ | GET /v1/projects/{id}/keys |
| Get Details | ✅ | GET /v1/keys/{id} |
| Update Key | ✅ | PATCH /v1/keys/{id} |
| Delete Key | ✅ | DELETE /v1/keys/{id} |
| Rotate Key | ✅ | POST /v1/keys/{id}/rotate |
| Usage Stats | ✅ | GET /v1/keys/{id}/usage |

All endpoints tested and working! ✨

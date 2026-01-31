"""Quick test of new endpoints"""
import requests
import json

BASE = "http://localhost:8000"
AUTH = {"Authorization": "Bearer test_key_12345"}

print("1. Health check...")
r = requests.get(f"{BASE}/health", timeout=5)
print(f"   {r.status_code} - {r.json().get('status')}")

print("\n2. Set limit...")
limit = {
    "limit_type": "monthly",
    "max_emissions_kg": 100,
    "max_runs": 10000
}
r = requests.post(f"{BASE}/v1/projects/550e8400-e29b-41d4-a716-446655440001/limits", 
                  json=limit, headers=AUTH, timeout=5)
print(f"   {r.status_code}")
if r.status_code == 201:
    print(f"   Limit ID: {r.json()['id']}")
else:
    print(f"   Error: {r.text[:100]}")

print("\n3. Get usage...")
r = requests.get(f"{BASE}/v1/projects/550e8400-e29b-41d4-a716-446655440001/usage",
                 headers=AUTH, timeout=5)
print(f"   {r.status_code}")
if r.status_code == 200:
    usage = r.json()
    print(f"   Limits: {len(usage.get('limits', []))}")
else:
    print(f"   Error: {r.text[:100]}")

print("\n4. Get alerts...")
r = requests.get(f"{BASE}/v1/alerts", headers=AUTH, timeout=5)
print(f"   {r.status_code}")
if r.status_code == 200:
    alerts = r.json()
    print(f"   Count: {alerts['count']}, Unread: {alerts['unread_count']}")
else:
    print(f"   Error: {r.text[:100]}")

print("\nDone!")

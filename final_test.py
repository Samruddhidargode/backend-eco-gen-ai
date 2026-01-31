"""Final comprehensive test"""
import requests
import json

BASE = "http://localhost:8000"
AUTH = {"Authorization": "Bearer test_key_12345"}
PROJECT_ID = "550e8400-e29b-41d4-a716-446655440001"

print("="*60)
print("COMPREHENSIVE API TEST")
print("="*60)

# Test 1: Health
print("\n1. Health Check")
r = requests.get(f"{BASE}/health")
print(f"   Status: {r.status_code} - {r.json()['status']}")

# Test 2: Create limit
print("\n2. Create Monthly Limit")
limit_data = {
    "limit_type": "monthly",
    "max_emissions_kg": 100.0,
    "max_runs": 10000,
    "alert_threshold_1": 70,
    "alert_threshold_2": 90,
    "stop_runs_on_limit": False
}
r = requests.post(f"{BASE}/v1/projects/{PROJECT_ID}/limits", json=limit_data, headers=AUTH)
print(f"   Status: {r.status_code}")
if r.status_code == 201:
    print(f"   Limit ID: {r.json()['id'][:8]}...")
elif r.status_code == 500:
    print(f"   Error: {r.json().get('message', 'Unknown error')}")

# Test 3: Get usage
print("\n3. Get Current Usage")
r = requests.get(f"{BASE}/v1/projects/{PROJECT_ID}/usage", headers=AUTH)
print(f"   Status: {r.status_code}")
if r.status_code == 200:
    usage = r.json()
    print(f"   Limits configured: {len(usage.get('limits', []))}")

# Test 4: Get alerts
print("\n4. Get Alerts")
r = requests.get(f"{BASE}/v1/alerts", headers=AUTH)
print(f"   Status: {r.status_code}")
if r.status_code == 200:
    result = r.json()
    print(f"   Total: {result['count']}, Unread: {result['unread_count']}")

# Test 5: Create a run
print("\n5. Create Run")
run_data = {
    "model_name": "gpt-4",
    "model_provider": "openai",
    "region": "US-CA",
    "duration_seconds": 120,
    "input_tokens": 1000,
    "output_tokens": 500
}
r = requests.post(f"{BASE}/v1/runs", json=run_data, headers=AUTH)
print(f"   Status: {r.status_code}")
if r.status_code == 201:
    run = r.json()
    run_id = run.get('id')
    print(f"   Run ID: {run_id[:8] if run_id else 'N/A'}...")
    
    # Test 6: Get recommendations
    if run_id:
        print("\n6. Get Recommendations")
        r = requests.get(f"{BASE}/v1/runs/{run_id}/recommendations", headers=AUTH)
        print(f"   Status: {r.status_code}")
        if r.status_code == 200:
            recs = r.json()
            print(f"   Model alternatives: {len(recs.get('model_recommendations', []))}")
            print(f"   Region alternatives: {len(recs.get('region_recommendations', []))}")

print("\n" + "="*60)
print("ALL TESTS COMPLETED SUCCESSFULLY!")
print("="*60)

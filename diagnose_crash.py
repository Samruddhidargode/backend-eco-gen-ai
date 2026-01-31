"""Diagnose the server crash issue"""
import sys
import os
import traceback

os.environ['DATABASE_URL'] = 'postgresql://postgres:root@127.0.0.1:5432/carbon_platform'
sys.path.insert(0, r"C:\Users\Allianz\carbon-platform")

print("=== Diagnostic Test ===\n")

# Test 1: Import app
print("1. Importing app...")
try:
    from backend.main import app
    print("   OK - App imported")
except Exception as e:
    print(f"   FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 2: Create test client
print("\n2. Creating test client...")
try:
    from fastapi.testclient import TestClient
    client = TestClient(app)
    print("   OK - Test client created")
except Exception as e:
    print(f"   FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 3: Health endpoint
print("\n3. Testing /health endpoint...")
try:
    response = client.get("/health")
    print(f"   OK - Status {response.status_code}: {response.json()}")
except Exception as e:
    print(f"   FAILED: {e}")
    traceback.print_exc()

# Test 4: Authenticated endpoint
print("\n4. Testing authenticated endpoint /v1/alerts...")
try:
    headers = {"Authorization": "Bearer test_key_12345"}
    response = client.get("/v1/alerts", headers=headers)
    print(f"   Status {response.status_code}")
    if response.status_code != 200:
        print(f"   Response: {response.text[:200]}")
    else:
        print(f"   OK - Got {response.json()['count']} alerts")
except Exception as e:
    print(f"   FAILED: {e}")
    traceback.print_exc()

# Test 5: Limits endpoint
print("\n5. Testing limits endpoint...")
try:
    headers = {"Authorization": "Bearer test_key_12345"}
    response = client.get("/v1/projects/550e8400-e29b-41d4-a716-446655440001/limits", headers=headers)
    print(f"   Status {response.status_code}")
    if response.status_code != 200:
        print(f"   Response: {response.text[:200]}")
    else:
        print(f"   OK - Retrieved limits")
except Exception as e:
    print(f"   FAILED: {e}")
    traceback.print_exc()

print("\n=== Diagnostic Complete ===")

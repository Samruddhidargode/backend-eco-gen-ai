"""Test on port 8001"""
import requests
import time

BASE = "http://localhost:8001"
AUTH = {"Authorization": "Bearer test_key_12345"}

print("Testing server stability...")

for i in range(5):
    print(f"\n[Test {i+1}/5]")
    
    # Health check
    r = requests.get(f"{BASE}/health", timeout=5)
    print(f"  Health: {r.status_code}")
    
    # Alerts
    r = requests.get(f"{BASE}/v1/alerts", headers=AUTH, timeout=5)
    print(f"  Alerts: {r.status_code} - {r.json()['count']} alerts")
    
    # Usage
    r = requests.get(f"{BASE}/v1/projects/550e8400-e29b-41d4-a716-446655440001/usage", 
                     headers=AUTH, timeout=5)
    print(f"  Usage: {r.status_code}")
    
    print(f"  Waiting 10s...")
    time.sleep(10)

print("\n✓ Server stayed alive for 50+ seconds!")
print("✓ No reload loop!")

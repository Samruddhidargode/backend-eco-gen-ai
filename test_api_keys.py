"""Test API Key Management endpoints"""
import requests
import json

BASE = "http://localhost:8000"
AUTH = {"Authorization": "Bearer test_key_12345"}
PROJECT_ID = "550e8400-e29b-41d4-a716-446655440001"

print("="*70)
print("API KEY MANAGEMENT TEST")
print("="*70)

# Test 1: List existing keys
print("\n1. List Existing API Keys")
r = requests.get(f"{BASE}/v1/projects/{PROJECT_ID}/keys", headers=AUTH)
print(f"   Status: {r.status_code}")
if r.status_code == 200:
    keys = r.json()
    print(f"   Found {len(keys)} keys:")
    for key in keys:
        print(f"   - {key['name']}: {key['key_prefix']}... (Active: {key['is_active']})")

# Test 2: Create new API key
print("\n2. Create New API Key")
new_key_data = {
    "name": "Test SDK Key",
    "description": "Key for testing SDK integration"
}
r = requests.post(f"{BASE}/v1/projects/{PROJECT_ID}/keys", json=new_key_data, headers=AUTH)
print(f"   Status: {r.status_code}")
if r.status_code == 201:
    result = r.json()
    new_key_id = result['id']
    new_key_secret = result['key']
    print(f"   ✓ Created key ID: {new_key_id[:8]}...")
    print(f"   ✓ Full key: {new_key_secret[:20]}...")
    print(f"   ✓ Warning: {result['warning']}")
    
    # Test 3: Get key details
    print("\n3. Get Key Details")
    r = requests.get(f"{BASE}/v1/keys/{new_key_id}", headers=AUTH)
    print(f"   Status: {r.status_code}")
    if r.status_code == 200:
        key_info = r.json()
        print(f"   Name: {key_info['name']}")
        print(f"   Prefix: {key_info['key_prefix']}")
        print(f"   Active: {key_info['is_active']}")
    
    # Test 4: Update key (rename)
    print("\n4. Update Key (Rename)")
    update_data = {"name": "Test SDK Key (Updated)"}
    r = requests.patch(f"{BASE}/v1/keys/{new_key_id}", json=update_data, headers=AUTH)
    print(f"   Status: {r.status_code}")
    if r.status_code == 200:
        print(f"   ✓ Renamed to: {r.json()['name']}")
    
    # Test 5: Get usage stats
    print("\n5. Get Key Usage Statistics")
    r = requests.get(f"{BASE}/v1/keys/{new_key_id}/usage", headers=AUTH)
    print(f"   Status: {r.status_code}")
    if r.status_code == 200:
        usage = r.json()
        print(f"   Created: {usage['created_at'][:10]}")
        print(f"   Last used: {usage['last_used_at'] or 'Never'}")
        print(f"   Project runs: {usage['project_stats']['total_runs']}")
    
    # Test 6: Rotate key
    print("\n6. Rotate API Key")
    r = requests.post(f"{BASE}/v1/keys/{new_key_id}/rotate", headers=AUTH)
    print(f"   Status: {r.status_code}")
    if r.status_code == 201:
        rotated = r.json()
        rotated_key_id = rotated['id']
        print(f"   ✓ New key ID: {rotated_key_id[:8]}...")
        print(f"   ✓ New key: {rotated['key'][:20]}...")
        print(f"   ✓ Name: {rotated['name']}")
        
        # Test 7: Verify old key is deactivated
        print("\n7. Verify Old Key Deactivated")
        r = requests.get(f"{BASE}/v1/keys/{new_key_id}", headers=AUTH)
        if r.status_code == 200:
            old_key = r.json()
            print(f"   Old key active: {old_key['is_active']} (should be False)")
        
        # Test 8: Delete the rotated key
        print("\n8. Delete Rotated Key")
        r = requests.delete(f"{BASE}/v1/keys/{rotated_key_id}", headers=AUTH)
        print(f"   Status: {r.status_code}")
        if r.status_code == 200:
            print(f"   ✓ {r.json()['message']}")
    
    # Test 9: List all keys including inactive
    print("\n9. List All Keys (Including Inactive)")
    r = requests.get(f"{BASE}/v1/projects/{PROJECT_ID}/keys?include_inactive=true", headers=AUTH)
    print(f"   Status: {r.status_code}")
    if r.status_code == 200:
        all_keys = r.json()
        print(f"   Total keys: {len(all_keys)}")
        for key in all_keys:
            status_icon = "✓" if key['is_active'] else "✗"
            print(f"   {status_icon} {key['name']}: {key['key_prefix']}...")

print("\n" + "="*70)
print("API KEY MANAGEMENT TESTS COMPLETE!")
print("="*70)

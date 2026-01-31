"""
Test authentication endpoints.

Run with: python test_auth.py
"""
import sys
import requests
import time
from datetime import datetime

BASE_URL = "http://localhost:8000"

# Test data
TEST_USER = {
    "email": f"test_{int(time.time())}@allianz.com",
    "password": "SecurePass123!",
    "full_name": "Test User Auth"
}

def print_section(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)

def test_signup():
    """Test user registration."""
    print_section("TEST 1: User Signup")
    
    response = requests.post(
        f"{BASE_URL}/v1/auth/signup",
        json=TEST_USER
    )
    
    print(f"Status: {response.status_code}")
    data = response.json()
    
    if response.status_code == 201:
        print("✅ Signup successful!")
        print(f"   User ID: {data['id']}")
        print(f"   Email: {data['email']}")
        print(f"   Name: {data['full_name']}")
        print(f"   Active: {data['is_active']}")
        return True
    else:
        print(f"❌ Signup failed: {data.get('detail')}")
        return False

def test_login():
    """Test user login and token generation."""
    print_section("TEST 2: User Login")
    
    response = requests.post(
        f"{BASE_URL}/v1/auth/login",
        json={
            "email": TEST_USER["email"],
            "password": TEST_USER["password"]
        }
    )
    
    print(f"Status: {response.status_code}")
    data = response.json()
    
    if response.status_code == 200:
        print("✅ Login successful!")
        print(f"   Access Token: {data['access_token'][:50]}...")
        print(f"   Refresh Token: {data['refresh_token'][:50]}...")
        print(f"   Token Type: {data['token_type']}")
        print(f"   Expires In: {data['expires_in']}s")
        return data['access_token'], data['refresh_token']
    else:
        print(f"❌ Login failed: {data.get('detail')}")
        return None, None

def test_get_current_user(access_token):
    """Test getting current user info."""
    print_section("TEST 3: Get Current User")
    
    response = requests.get(
        f"{BASE_URL}/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    
    print(f"Status: {response.status_code}")
    data = response.json()
    
    if response.status_code == 200:
        print("✅ Got user info!")
        print(f"   User ID: {data['id']}")
        print(f"   Email: {data['email']}")
        print(f"   Name: {data['full_name']}")
        print(f"   Active: {data['is_active']}")
        print(f"   Email Verified: {data['email_verified']}")
        print(f"   Created: {data['created_at']}")
        return True
    else:
        print(f"❌ Failed: {data.get('detail')}")
        return False

def test_protected_endpoint(access_token):
    """Test accessing protected endpoint with JWT token."""
    print_section("TEST 4: Protected Endpoint (Create Run)")
    
    response = requests.post(
        f"{BASE_URL}/v1/runs",
        headers={"Authorization": f"Bearer {access_token}"},
        json={
            "model_name": "gpt-4",
            "model_provider": "openai",
            "region": "US-CA",
            "duration_seconds": 60,
            "input_tokens": 500,
            "output_tokens": 250
        }
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 201:
        data = response.json()
        print("✅ Run created with JWT auth!")
        print(f"   Run ID: {data['id']}")
        print(f"   Emissions: {data['emissions_total_g']:.2f}g CO2")
        return True
    else:
        print(f"❌ Failed: {response.text}")
        return False

def test_refresh_token(refresh_token):
    """Test refreshing access token."""
    print_section("TEST 5: Refresh Access Token")
    
    response = requests.post(
        f"{BASE_URL}/v1/auth/refresh",
        json={"refresh_token": refresh_token}
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Token refreshed!")
        print(f"   New Access Token: {data['access_token'][:50]}...")
        print(f"   New Refresh Token: {data['refresh_token'][:50]}...")
        return data['access_token']
    else:
        print(f"❌ Failed: {response.json().get('detail')}")
        return None

def test_change_password(access_token):
    """Test changing password."""
    print_section("TEST 6: Change Password")
    
    response = requests.patch(
        f"{BASE_URL}/v1/auth/change-password",
        headers={"Authorization": f"Bearer {access_token}"},
        json={
            "current_password": TEST_USER["password"],
            "new_password": "NewSecurePass456!"
        }
    )
    
    print(f"Status: {response.status_code}")
    data = response.json()
    
    if response.status_code == 200:
        print("✅ Password changed!")
        print(f"   Message: {data['message']}")
        return True
    else:
        print(f"❌ Failed: {data.get('detail')}")
        return False

def test_logout(access_token):
    """Test logout."""
    print_section("TEST 7: Logout")
    
    response = requests.post(
        f"{BASE_URL}/v1/auth/logout",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    
    print(f"Status: {response.status_code}")
    data = response.json()
    
    if response.status_code == 200:
        print("✅ Logged out!")
        print(f"   Message: {data['message']}")
        return True
    else:
        print(f"❌ Failed: {data.get('detail')}")
        return False

def test_invalid_token():
    """Test with invalid token."""
    print_section("TEST 8: Invalid Token")
    
    response = requests.get(
        f"{BASE_URL}/v1/auth/me",
        headers={"Authorization": "Bearer invalid_token_12345"}
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 401:
        print("✅ Correctly rejected invalid token!")
        print(f"   Error: {response.json().get('detail')}")
        return True
    else:
        print(f"❌ Should have returned 401")
        return False

# Run all tests
if __name__ == "__main__":
    print("\n" + "#" * 70)
    print("# AUTHENTICATION ENDPOINT TESTS")
    print("#" * 70)
    
    results = []
    
    # Test 1: Signup
    results.append(("Signup", test_signup()))
    
    # Test 2: Login
    access_token, refresh_token = test_login()
    results.append(("Login", access_token is not None))
    
    if access_token:
        # Test 3: Get current user
        results.append(("Get Current User", test_get_current_user(access_token)))
        
        # Test 4: Protected endpoint
        results.append(("Protected Endpoint", test_protected_endpoint(access_token)))
        
        # Test 5: Refresh token
        new_access_token = test_refresh_token(refresh_token)
        results.append(("Refresh Token", new_access_token is not None))
        
        if new_access_token:
            # Test 6: Change password
            results.append(("Change Password", test_change_password(new_access_token)))
            
            # Test 7: Logout
            results.append(("Logout", test_logout(new_access_token)))
    
    # Test 8: Invalid token
    results.append(("Invalid Token", test_invalid_token()))
    
    # Summary
    print_section("TEST SUMMARY")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\n{'='*70}")
    print(f"PASSED: {passed}/{total}")
    print(f"{'='*70}\n")
    
    sys.exit(0 if passed == total else 1)

"""
Example 3: Authentication - User Signup and Login

This example shows how to:
1. Register a new user account
2. Login and get JWT tokens
3. Use JWT tokens for API requests
4. Get current user information
"""

from carbon_platform_sdk import CarbonPlatformClient

# Step 1: Register a new user
print("=" * 60)
print("STEP 1: User Registration")
print("=" * 60)

# Use temporary client (no auth needed for signup)
temp_client = CarbonPlatformClient(
    api_key="dummy",  # Required but not used for signup
    base_url="http://localhost:8000"
)

try:
    user = temp_client.signup(
        email="demo@example.com",
        password="SecurePass123!",
        full_name="Demo User"
    )
    print(f"✅ User registered!")
    print(f"   Email: {user['email']}")
    print(f"   Name: {user['full_name']}")
    print(f"   ID: {user['id']}")
except Exception as e:
    print(f"⚠️  Registration failed (user might already exist): {e}")

temp_client.close()

# Step 2: Login and get JWT tokens
print("\n" + "=" * 60)
print("STEP 2: User Login")
print("=" * 60)

client = CarbonPlatformClient(
    access_token="temporary",  # Will be replaced by login()
    base_url="http://localhost:8000"
)

try:
    tokens = client.login(
        email="demo@example.com",
        password="SecurePass123!"
    )
    
    print("✅ Login successful!")
    print(f"   Access Token: {tokens['access_token'][:50]}...")
    print(f"   Refresh Token: {tokens['refresh_token'][:50]}...")
    print(f"   Expires in: {tokens['expires_in']} seconds")
    
    # Step 3: Get current user info
    print("\n" + "=" * 60)
    print("STEP 3: Get Current User")
    print("=" * 60)
    
    user_info = client.get_current_user()
    print(f"✅ Authenticated as:")
    print(f"   Email: {user_info['email']}")
    print(f"   Name: {user_info['full_name']}")
    print(f"   Active: {user_info['is_active']}")
    print(f"   Email Verified: {user_info['email_verified']}")
    print(f"   Member since: {user_info['created_at']}")
    
    # Step 4: Use authenticated client for other operations
    print("\n" + "=" * 60)
    print("STEP 4: Create Run (Authenticated)")
    print("=" * 60)
    
    run = client.create_run(
        model_name="gpt-4",
        model_provider="openai",
        region="US-CA",
        duration_seconds=60,
        input_tokens=500,
        output_tokens=250
    )
    
    print(f"✅ Run created with JWT authentication!")
    print(f"   Run ID: {run['id']}")
    print(f"   Emissions: {run['emissions_total_g']:.2f}g CO2")

except Exception as e:
    print(f"❌ Error: {e}")

finally:
    client.close()

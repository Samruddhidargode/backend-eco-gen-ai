"""
Quick script to get user_id and alert_id for Postman testing.
"""
import sys
sys.path.insert(0, 'C:\\Users\\Allianz\\carbon-platform')

from backend.database import SessionLocal
from backend.models.extended_models import User, Alert
from sqlalchemy import text
import uuid

db = SessionLocal()

print("=" * 60)
print("GETTING TEST IDs FOR POSTMAN")
print("=" * 60)

# 1. Check for existing users
print("\n1. CHECKING USERS TABLE...")
users = db.query(User).limit(5).all()

if users:
    print(f"   ✅ Found {len(users)} user(s):")
    for user in users:
        print(f"      - {user.email} → ID: {user.id}")
        print(f"        Use this user_id: {user.id}")
else:
    print("   ❌ No users found. Creating test user...")
    
    # Create a test user
    test_user = User(
        id=uuid.uuid4(),
        email="test@allianz.com",
        full_name="Test User",
        hashed_password="test_hash_12345",  # Not real, just for testing
        is_active=True
    )
    
    db.add(test_user)
    db.commit()
    db.refresh(test_user)
    
    print(f"   ✅ Created test user:")
    print(f"      Email: {test_user.email}")
    print(f"      ID: {test_user.id}")
    print(f"      Use this user_id: {test_user.id}")

# 2. Check for alerts
print("\n2. CHECKING ALERTS TABLE...")
alerts = db.query(Alert).limit(5).all()

if alerts:
    print(f"   ✅ Found {len(alerts)} alert(s):")
    for alert in alerts:
        print(f"      - {alert.severity} alert → ID: {alert.id}")
        print(f"        Message: {alert.message[:50]}...")
else:
    print("   ❌ No alerts found.")
    print("   ℹ️  Alerts are auto-generated when you exceed limits.")
    print("\n   TO GENERATE ALERTS:")
    print("   1. Create a monthly limit (max_runs: 5)")
    print("   2. Create 4+ runs (triggers 70% threshold alert)")
    print("   3. Then GET /v1/alerts to see alert IDs")

# 3. Get project info
print("\n3. PROJECT INFO...")
result = db.execute(text("SELECT id, name FROM projects LIMIT 1")).fetchone()
if result:
    print(f"   Project: {result[1]}")
    print(f"   ID: {result[0]}")

# 4. Get API key for reference
print("\n4. API KEY INFO...")
result = db.execute(text("SELECT key_prefix, name FROM api_keys WHERE is_active = true LIMIT 1")).fetchone()
if result:
    print(f"   Active Key: {result[1]}")
    print(f"   Prefix: {result[0]}")

print("\n" + "=" * 60)
print("COPY THESE VALUES TO POSTMAN:")
print("=" * 60)

# Final summary
user = db.query(User).first()
if user:
    print(f"\n📝 user_id = {user.id}")
else:
    print(f"\n📝 user_id = (no users - see above to create)")

alert = db.query(Alert).first()
if alert:
    print(f"📝 alert_id = {alert.id}")
else:
    print(f"📝 alert_id = (no alerts yet - create runs to trigger)")

print("\n" + "=" * 60)

db.close()

"""Quick test to verify password hashing works."""
from passlib.context import CryptContext
from sqlalchemy import create_engine, text
from backend.config import settings

engine = create_engine(settings.database_url)
conn = engine.connect()
result = conn.execute(text('SELECT email, password_hash FROM users WHERE email = \'admin@allianz.com\'')).fetchone()

print(f"Email: {result[0]}")
print(f"Hash starts with: {result[1][:30]}...")

pwd = CryptContext(schemes=["argon2"], deprecated="auto")
verified = pwd.verify("Admin123!", result[1])
print(f"Password 'Admin123!' verified: {verified}")

conn.close()

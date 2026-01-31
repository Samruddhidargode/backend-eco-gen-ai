"""Single simple request test"""
import requests
import time

time.sleep(2)  # Wait for server to be ready

print("Making request to /health...")
try:
    r = requests.get("http://localhost:8000/health", timeout=5)
    print(f"Success: {r.status_code}")
    print(r.json())
except Exception as e:
    print(f"Error: {e}")

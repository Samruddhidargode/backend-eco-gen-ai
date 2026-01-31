"""
Development server runner with proper reload configuration.
This uses uvicorn CLI directly which only watches .py files.
"""
import os
import subprocess
import sys

# Set environment variables
os.environ["DATABASE_URL"] = "postgresql://postgres:root@127.0.0.1:5432/carbon_platform"
os.environ["PYTHONPATH"] = os.path.dirname(os.path.abspath(__file__))

# Run uvicorn with CLI (better than uvicorn.run() for dev)
subprocess.run([
    sys.executable, "-m", "uvicorn",
    "backend.main:app",
    "--host", "0.0.0.0",
    "--port", "8000",
    "--reload",
    "--reload-exclude", "*.log",
    "--reload-exclude", "logs/*",
    "--reload-exclude", "test_*.py"
])

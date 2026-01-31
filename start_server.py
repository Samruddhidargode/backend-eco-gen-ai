"""
Start the Carbon Platform API server.
This script properly sets up the environment before starting uvicorn.
"""
import os
import sys

# Add parent directory to path so backend module can be imported
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set database URL explicitly
os.environ["DATABASE_URL"] = "postgresql://postgres:root@127.0.0.1:5432/carbon_platform"

if __name__ == "__main__":
    import uvicorn
    
    # Configure logging
    log_config = uvicorn.config.LOGGING_CONFIG
    log_config["formatters"]["default"]["fmt"] = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,  # Disable reload - logs trigger restart loop
        log_level="info"
    )

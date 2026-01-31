"""Minimal server to test if issue is in routers"""
import os
import sys
os.environ["DATABASE_URL"] = "postgresql://postgres:root@127.0.0.1:5432/carbon_platform"
sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI
import uvicorn

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/test")
def test():
    return {"message": "test endpoint"}

if __name__ == "__main__":
    print("Starting MINIMAL server on port 8002...")
    uvicorn.run(app, host="0.0.0.0", port=8002, reload=False)

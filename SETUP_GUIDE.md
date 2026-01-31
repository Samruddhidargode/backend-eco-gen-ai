# ECO GEN AI - Complete Setup Guide

## Overview

This is the complete backend setup for the ECO GEN AI Carbon Platform. Follow these steps in order.

## Prerequisites Checklist

- [x] PostgreSQL 18.1 installed
- [x] Python 3.14.2 installed
- [ ] Redis installed (optional, for caching)
- [ ] ElectricityMap API key (will add later)

## Step-by-Step Setup

### Step 1: Database Setup

1. **Connect to PostgreSQL**:
   ```powershell
   psql -U postgres
   ```

2. **Create database**:
   ```sql
   CREATE DATABASE carbon_platform;
   \c carbon_platform
   ```

3. **Install TimescaleDB extension**:
   ```sql
   CREATE EXTENSION IF NOT EXISTS timescaledb;
   CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
   ```

4. **Run setup script**:
   ```powershell
   # From PowerShell
   cd C:\Users\Allianz\carbon-platform
   psql -U postgres -d carbon_platform -f database\setup.sql
   ```

   This creates:
   - All tables (organizations, projects, runs, emissions, etc.)
   - TimescaleDB hypertable for raw_metrics
   - Sample data (test organization, project, API key)
   - Static carbon intensity data for Allianz markets

### Step 2: Python Environment

1. **Create virtual environment**:
   ```powershell
   cd C:\Users\Allianz\carbon-platform\backend
   python -m venv venv
   ```

2. **Activate environment**:
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```

### Step 3: Configuration

1. **Copy environment template**:
   ```powershell
   copy .env.example .env
   ```

2. **Edit `.env` file** with your PostgreSQL credentials:
   ```env
   DATABASE_URL=postgresql://postgres:your_password@localhost:5432/carbon_platform
   ```

   Leave ElectricityMap API key empty for now:
   ```env
   ELECTRICITYMAP_API_KEY=
   ```

### Step 4: Verify Database Connection

Run a quick test:

```powershell
python -c "from database import engine; print('Database connected!' if engine else 'Failed')"
```

### Step 5: Start the Backend

```powershell
python main.py
```

You should see:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Starting ECO GEN AI Carbon Platform API
INFO:     Database initialized successfully
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Step 6: Test the API

1. **Open browser to**: http://localhost:8000/docs

2. **Test health endpoint**:
   ```powershell
   curl http://localhost:8000/health
   ```

3. **Test with sample API key**:
   ```powershell
   $headers = @{ "Authorization" = "Bearer test_key_12345" }
   Invoke-RestMethod -Uri "http://localhost:8000/v1/runs" -Headers $headers
   ```

## What's Working Now

✅ Database with TimescaleDB
✅ All tables created
✅ Sample data loaded
✅ FastAPI server running
✅ API authentication
✅ Telemetry ingestion endpoint
✅ Runs management
✅ Energy computation
✅ Static carbon intensity (fallback)
✅ Confidence scoring
✅ Dashboard endpoints

## What's Pending

⏳ ElectricityMap API integration (waiting for your API key)
⏳ SDK development (next phase)
⏳ Frontend integration with Next.js
⏳ Hardware calibration profiles

## Verifying the Setup

### Check Database Tables

```sql
-- Connect to database
psql -U postgres -d carbon_platform

-- List all tables
\dt

-- Check sample data
SELECT * FROM organizations;
SELECT * FROM projects;
SELECT * FROM carbon_intensity_static;

-- Verify TimescaleDB hypertable
SELECT * FROM timescaledb_information.hypertables;
```

### Test API Endpoints

1. **Health Check**:
   ```powershell
   Invoke-RestMethod http://localhost:8000/health
   ```

2. **Get Supported Zones**:
   ```powershell
   Invoke-RestMethod http://localhost:8000/v1/zones
   ```

3. **Create a Run** (with authentication):
   ```powershell
   $headers = @{
       "Authorization" = "Bearer test_key_12345"
       "Content-Type" = "application/json"
   }
   
   $body = @{
       name = "Test Run"
       metadata = @{
           test = "true"
       }
   } | ConvertTo-Json
   
   Invoke-RestMethod -Uri "http://localhost:8000/v1/runs" -Method Post -Headers $headers -Body $body
   ```

## Troubleshooting

### Issue: "Database connection failed"
**Solution**: Check PostgreSQL is running and credentials in `.env` are correct

```powershell
# Check PostgreSQL service
Get-Service -Name postgresql*
```

### Issue: "TimescaleDB extension not found"
**Solution**: Install TimescaleDB extension for PostgreSQL 18

### Issue: "Import errors"
**Solution**: Ensure virtual environment is activated and all dependencies installed

```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Issue: "Port 8000 already in use"
**Solution**: Change port in `.env` or kill existing process

```powershell
# Find process using port 8000
Get-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess

# Kill it
Stop-Process -Id <PID>
```

## Next Steps

Once backend is running:

1. **Add ElectricityMap API Key**: We'll add this when you're ready to test real carbon intensity data

2. **Develop SDK**: Create Python SDK for telemetry collection

3. **Connect Frontend**: Integrate with your Next.js app in `eco-gen-ai/`

4. **Test End-to-End**: Run complete flow from SDK → Backend → Database → Dashboard

## Architecture Recap

```
┌─────────────────┐
│   Python SDK    │  ← To be developed
│   (Telemetry)   │
└────────┬────────┘
         │ HTTP (batched)
         ▼
┌─────────────────┐
│  FastAPI API    │  ✅ Running
│   (Backend)     │
└────────┬────────┘
         ▼
┌─────────────────┐
│  PostgreSQL +   │  ✅ Configured
│  TimescaleDB    │
└─────────────────┘
         │
         ▼
┌─────────────────┐
│   Next.js UI    │  ⏳ Pending integration
│   (Dashboard)   │
└─────────────────┘
```

## Questions to Answer Before Proceeding

1. **Is the backend running successfully?**
   - Can you access http://localhost:8000/docs ?

2. **Can you create test runs?**
   - Try the API endpoint examples above

3. **Ready to integrate with frontend?**
   - Your Next.js app is in `eco-gen-ai/`

4. **Want to develop SDK next?**
   - I can create the Python SDK for telemetry collection

**Let me know what you want to tackle next!**

# ECO GEN AI - Backend Complete ✅

## 🎉 What's Been Created

### Directory Structure
```
carbon-platform/
├── database/
│   └── setup.sql                    ✅ Complete DB schema + TimescaleDB
│
├── backend/
│   ├── main.py                      ✅ FastAPI application
│   ├── config.py                    ✅ Settings management
│   ├── database.py                  ✅ DB connection & session
│   ├── auth.py                      ✅ API key authentication
│   │
│   ├── models/
│   │   ├── sql_models.py            ✅ Relational tables (Postgres)
│   │   ├── timeseries_models.py     ✅ TimescaleDB models
│   │   └── schemas.py               ✅ Pydantic validation
│   │
│   ├── services/
│   │   ├── energy_service.py        ✅ Energy integration
│   │   ├── carbon_intensity_service.py  ✅ ElectricityMap + fallback
│   │   ├── confidence_service.py    ✅ Confidence scoring
│   │   └── emissions_service.py     ✅ Emissions calculation
│   │
│   ├── routers/
│   │   ├── telemetry.py             ✅ Telemetry ingestion
│   │   ├── runs.py                  ✅ Run management
│   │   └── dashboard.py             ✅ Analytics endpoints
│   │
│   ├── logs/
│   ├── requirements.txt             ✅ Dependencies
│   ├── .env.example                 ✅ Config template
│   ├── .gitignore                   ✅ Git exclusions
│   ├── test_setup.py                ✅ Verification script
│   └── README.md                    ✅ Documentation
│
├── SETUP_GUIDE.md                   ✅ Complete setup instructions
└── README.md                        (to be created)
```

## 📊 Database Schema

### Relational Tables (PostgreSQL)
1. **organizations** - Allianz business units
2. **projects** - AI applications
3. **api_keys** - Authentication tokens
4. **runs** - Execution sessions
5. **emissions** - Computed results
6. **calibration_profiles** - Hardware calibration
7. **carbon_intensity_static** - Fallback carbon data

### Time-Series (TimescaleDB)
8. **raw_metrics** - Telemetry hypertable (auto-partitioned)

### Pre-loaded Data
- ✅ Sample organization: "Allianz Technology"
- ✅ Sample project: "Claims Processing AI"
- ✅ Test API key: `test_key_12345`
- ✅ 14 carbon zones (IN, DE, FR, IT, GB, US, CN, JP, AU, etc.)

## 🔧 Core Services

### 1. Energy Service
- Integrates power over time → energy (kWh)
- Trapezoidal integration algorithm
- Per-component breakdown (CPU/GPU/RAM)

### 2. Carbon Intensity Service
- **Primary**: ElectricityMap API (when key provided)
- **Fallback**: Static database values
- **Caching**: 24-hour TTL
- **Zones**: 14 Allianz markets

### 3. Confidence Service
- Method-based scoring (RAPL=0.90, TDP=0.65, etc.)
- Weighted average across components
- Color-coded confidence levels

### 4. Emissions Service
- Orchestrates all services
- Energy × Carbon Intensity = Emissions
- Stores results with confidence
- Relatable metrics (trees, km, homes)

## 🌐 API Endpoints

### Telemetry (SDK → Backend)
```
POST /v1/telemetry
```
Ingests batched hardware measurements

### Runs Management
```
POST   /v1/runs              # Create run
GET    /v1/runs              # List runs
GET    /v1/runs/{id}         # Get details
PATCH  /v1/runs/{id}         # Update status
POST   /v1/runs/{id}/compute # Compute emissions
GET    /v1/runs/{id}/emissions # Get results
```

### Dashboard
```
GET /v1/dashboard/summary    # High-level metrics
GET /v1/dashboard/projects   # Project summaries
GET /v1/dashboard/trends     # Time-series data
```

### Utility
```
GET /health                  # Health check
GET /v1/zones                # Supported zones
```

## 🔐 Authentication

Bearer token authentication:
```
Authorization: Bearer sk_live_your_key_here
```

## 🚀 Quick Start Commands

### 1. Setup Database
```powershell
psql -U postgres -c "CREATE DATABASE carbon_platform"
psql -U postgres -d carbon_platform -f database\setup.sql
```

### 2. Install Backend
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Configure
```powershell
copy .env.example .env
# Edit .env with your PostgreSQL password
```

### 4. Test Setup
```powershell
python test_setup.py
```

### 5. Run Server
```powershell
python main.py
```

### 6. Access API
```
http://localhost:8000/docs
```

## 🎯 What This Backend Does

### ✅ Ready Now
1. ✅ Authenticate API requests
2. ✅ Ingest telemetry from SDK
3. ✅ Store raw metrics in TimescaleDB
4. ✅ Compute energy from power measurements
5. ✅ Fetch carbon intensity (with fallback)
6. ✅ Calculate emissions with confidence
7. ✅ Provide dashboard APIs
8. ✅ Support 14 Allianz global markets

### ⏳ Pending (After SDK)
1. ⏳ Real telemetry data (SDK in development)
2. ⏳ ElectricityMap API (waiting for your key)
3. ⏳ Hardware calibration profiles
4. ⏳ Real-time computation triggers

## 📐 Architecture Flow

```
┌─────────────────────────────────────────────────┐
│                  Python SDK                      │
│           (to be developed next)                 │
│                                                  │
│  • Sample CPU/GPU/RAM power                      │
│  • Buffer metrics                                │
│  • Send batches                                  │
└────────────────────┬────────────────────────────┘
                     │ HTTP POST /v1/telemetry
                     ▼
┌─────────────────────────────────────────────────┐
│              FastAPI Backend ✅                  │
│                                                  │
│  1. Authenticate (API key)                       │
│  2. Validate schema                              │
│  3. Store in TimescaleDB                         │
│  4. Compute energy (integration)                 │
│  5. Fetch carbon intensity                       │
│  6. Calculate emissions                          │
│  7. Score confidence                             │
│  8. Store results                                │
└────────────────────┬────────────────────────────┘
                     ▼
┌─────────────────────────────────────────────────┐
│          PostgreSQL + TimescaleDB ✅             │
│                                                  │
│  • raw_metrics (hypertable)                      │
│  • projects, runs, emissions                     │
│  • carbon_intensity_static                       │
└────────────────────┬────────────────────────────┘
                     ▼
┌─────────────────────────────────────────────────┐
│            Next.js Dashboard ⏳                  │
│          (your eco-gen-ai app)                   │
│                                                  │
│  • Emissions over time                           │
│  • Confidence visualization                      │
│  • Project comparisons                           │
│  • ESG reports                                   │
└─────────────────────────────────────────────────┘
```

## 🧪 Testing Checklist

Run `test_setup.py` to verify:
- [x] All imports work
- [x] Database connection
- [x] Tables exist
- [x] TimescaleDB active
- [x] Sample data loaded
- [x] Carbon service works

## 🔮 Next Steps

### Option 1: Develop Python SDK
Create telemetry collection SDK:
- Hardware sampling (CPU/GPU/RAM)
- Batching and export
- Agent lifecycle

### Option 2: Connect Frontend
Integrate backend with Next.js:
- API client
- Dashboard components
- Charts and visualizations

### Option 3: Add ElectricityMap
Configure real carbon intensity:
- Get API key
- Test live data
- Compare with static fallback

## 📝 Important Notes

### ElectricityMap API
When you get the API key:
1. Add to `.env`: `ELECTRICITYMAP_API_KEY=your_key`
2. Service will automatically use live data
3. Falls back to static if API fails

### Confidence Transparency
The platform shows confidence for every measurement:
- **0.90+**: Direct hardware (RAPL, NVML)
- **0.70-0.89**: Calibrated estimation
- **0.50-0.69**: TDP-based
- **< 0.50**: Heuristic

### Carbon Intensity Zones
Pre-configured for Allianz markets:
- 🇮🇳 India (IN)
- 🇩🇪 Germany (DE)
- 🇫🇷 France (FR)
- 🇮🇹 Italy (IT)
- 🇬🇧 UK (GB)
- 🇺🇸 USA (US)
- 🇨🇳 China (CN)
- 🇯🇵 Japan (JP)
- 🇦🇺 Australia (AU)
- 🇨🇭 Switzerland (CH)
- 🇦🇹 Austria (AT)

## 💡 Design Principles

1. **Separation of Concerns**
   - SDK: Only measurement
   - Backend: All computation
   - Frontend: Visualization

2. **Honest Uncertainty**
   - Always show confidence
   - Transparent methods
   - No false precision

3. **Extensibility**
   - Easy to add new zones
   - Hardware calibration ready
   - Multiple carbon sources

4. **Production-Ready**
   - Proper error handling
   - Logging and monitoring
   - API authentication
   - Scalable architecture

## 🎯 Success Criteria

You'll know it's working when:
1. ✅ `test_setup.py` passes all checks
2. ✅ API docs load at `/docs`
3. ✅ Can create runs with test API key
4. ✅ Dashboard endpoints return data
5. ⏳ SDK can send telemetry
6. ⏳ Emissions computed automatically
7. ⏳ Frontend displays results

---

**Ready to proceed?** Choose your next step:
1. 🐍 Build Python SDK for telemetry
2. ⚛️ Connect Next.js frontend
3. 🌍 Configure ElectricityMap API
4. 🧪 Run validation experiments

Let me know what you want to tackle next!

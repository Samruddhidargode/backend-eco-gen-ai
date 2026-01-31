# ECO GEN AI - Carbon Platform Backend

Production-ready FastAPI backend for carbon emissions tracking and analysis.

## Architecture

```
Backend (FastAPI)
├── Telemetry Ingestion (TimescaleDB)
├── Energy Computation
├── Carbon Intensity (ElectricityMap API)
├── Emissions Calculation
└── Confidence Scoring
```

## Tech Stack

- **Framework**: FastAPI 0.115
- **Database**: PostgreSQL 18.1 + TimescaleDB extension
- **ORM**: SQLAlchemy 2.0
- **Authentication**: API Keys (Bearer tokens)
- **Cache**: Redis (for carbon intensity)

## Quick Start

### 1. Prerequisites

- Python 3.14.2
- PostgreSQL 18.1 with TimescaleDB extension
- Redis (optional, for caching)

### 2. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env with your database credentials
```

### 4. Setup Database

Connect to PostgreSQL and run:

```bash
psql -U postgres -d carbon_platform -f ../database/setup.sql
```

This will:
- Enable TimescaleDB extension
- Create all tables
- Set up hypertables
- Insert sample data

### 5. Run Development Server

```bash
python main.py
```

Or with uvicorn:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Access API

- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health
- **Root**: http://localhost:8000/

## API Endpoints

### Telemetry
- `POST /v1/telemetry` - Ingest telemetry batch
- `GET /v1/telemetry/health` - Health check

### Runs
- `POST /v1/runs` - Create new run
- `GET /v1/runs` - List runs
- `GET /v1/runs/{id}` - Get run details
- `PATCH /v1/runs/{id}` - Update run status
- `POST /v1/runs/{id}/compute` - Compute emissions
- `GET /v1/runs/{id}/emissions` - Get emissions

### Dashboard
- `GET /v1/dashboard/summary` - High-level metrics
- `GET /v1/dashboard/projects` - Project summaries
- `GET /v1/dashboard/trends` - Emissions trends

## Authentication

All endpoints (except health checks) require API key authentication:

```bash
curl -H "Authorization: Bearer sk_live_your_key" \
     http://localhost:8000/v1/runs
```

### Test API Key

For development, use the sample key from database setup:
- **Key**: `test_key_12345`
- **Project**: "Claims Processing AI"

## Database Schema

### Relational Tables (Postgres)
- `organizations` - Business units
- `projects` - AI applications
- `api_keys` - Authentication
- `runs` - Execution sessions
- `emissions` - Computed results
- `calibration_profiles` - Hardware calibration

### Time-Series (TimescaleDB)
- `raw_metrics` - Telemetry data (hypertable)

## Configuration

Key settings in `.env`:

```env
DATABASE_URL=postgresql://postgres:password@localhost:5432/carbon_platform
ELECTRICITYMAP_API_KEY=your-key-here
REDIS_URL=redis://localhost:6379/0
CORS_ORIGINS=http://localhost:3000
LOG_LEVEL=INFO
```

## ElectricityMap Integration

Configure API key in `.env`:

```env
ELECTRICITYMAP_API_KEY=your-api-key
```

Supported zones (Allianz markets):
- `IN` - India
- `DE` - Germany
- `FR` - France
- `IT` - Italy
- `GB` - United Kingdom
- `US` - United States
- `CN` - China
- `JP` - Japan
- `AU` - Australia
- `CH` - Switzerland
- `AT` - Austria

## Development

### Run Tests

```bash
pytest
```

### Format Code

```bash
black .
```

### Type Checking

```bash
mypy .
```

## Project Structure

```
backend/
├── main.py              # FastAPI app
├── config.py            # Configuration
├── database.py          # Database connection
├── auth.py              # Authentication
├── models/              # Data models
│   ├── sql_models.py    # SQLAlchemy models
│   ├── timeseries_models.py  # TimescaleDB model
│   └── schemas.py       # Pydantic schemas
├── services/            # Business logic
│   ├── energy_service.py
│   ├── carbon_intensity_service.py
│   ├── confidence_service.py
│   └── emissions_service.py
└── routers/             # API endpoints
    ├── telemetry.py
    ├── runs.py
    └── dashboard.py
```

## Deployment

### Production Checklist

- [ ] Change `SECRET_KEY` in `.env`
- [ ] Set `API_RELOAD=False`
- [ ] Configure production database
- [ ] Set up Redis for caching
- [ ] Configure proper CORS origins
- [ ] Enable SSL/TLS
- [ ] Set up logging to file/service
- [ ] Configure rate limiting
- [ ] Set up monitoring (Prometheus)

### Docker (Optional)

```dockerfile
FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Support

For questions or issues:
1. Check API docs at `/docs`
2. Review logs in `logs/carbon-platform.log`
3. Verify database connectivity
4. Check ElectricityMap API status

## License

Proprietary - Allianz Technology

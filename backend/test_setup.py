"""
Quick test script to verify backend setup.

Run this after setting up the database and installing dependencies.
"""
import sys
import asyncio


def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")
    try:
        from config import settings
        from database import engine, get_db
        from models import sql_models, timeseries_models, schemas
        from services import emissions_service, carbon_intensity_service
        from routers import telemetry, runs, dashboard
        from auth import verify_api_key
        print("✅ All imports successful")
        return True
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False


def test_database_connection():
    """Test database connectivity."""
    print("\nTesting database connection...")
    try:
        from database import engine
        from sqlalchemy import text
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            print("✅ Database connection successful")
            return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        print("\n  Make sure:")
        print("  1. PostgreSQL is running")
        print("  2. Database 'carbon_platform' exists")
        print("  3. Credentials in .env are correct")
        return False


def test_tables_exist():
    """Test that required tables exist."""
    print("\nTesting database tables...")
    try:
        from database import engine
        from sqlalchemy import text
        
        required_tables = [
            'organizations',
            'projects',
            'api_keys',
            'runs',
            'emissions',
            'raw_metrics',
            'carbon_intensity_static'
        ]
        
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
            """))
            existing_tables = [row[0] for row in result]
            
            missing = [t for t in required_tables if t not in existing_tables]
            
            if missing:
                print(f"❌ Missing tables: {missing}")
                print("\n  Run: psql -U postgres -d carbon_platform -f database\\setup.sql")
                return False
            else:
                print(f"✅ All {len(required_tables)} tables exist")
                return True
                
    except Exception as e:
        print(f"❌ Table check failed: {e}")
        return False


def test_timescaledb():
    """Test TimescaleDB extension."""
    print("\nTesting TimescaleDB extension...")
    try:
        from database import engine
        from sqlalchemy import text
        
        with engine.connect() as conn:
            # Check if extension exists
            result = conn.execute(text(
                "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'timescaledb')"
            ))
            has_timescaledb = result.scalar()
            
            if not has_timescaledb:
                print("⚠️  TimescaleDB not installed (optional)")
                print("   Backend will work without it, but time-series queries will be slower")
                print("   To install: https://docs.timescale.com/install/latest/")
                return True  # Non-critical
            
            # If installed, check hypertables
            result = conn.execute(text("SELECT * FROM timescaledb_information.hypertables"))
            hypertables = list(result)
            
            if hypertables:
                print(f"✅ TimescaleDB active with {len(hypertables)} hypertable(s)")
                for ht in hypertables:
                    print(f"   - {ht.hypertable_name}")
                return True
            else:
                print("⚠️  TimescaleDB installed but no hypertables found")
                return True  # Non-critical
                
    except Exception as e:
        print(f"⚠️  TimescaleDB check skipped: {e}")
        print("   Backend will work without it")
        return True  # Non-critical


def test_sample_data():
    """Test that sample data was loaded."""
    print("\nTesting sample data...")
    try:
        from database import SessionLocal
        from models.sql_models import Organization, Project, CarbonIntensityStatic
        
        db = SessionLocal()
        
        org_count = db.query(Organization).count()
        project_count = db.query(Project).count()
        zone_count = db.query(CarbonIntensityStatic).count()
        
        print(f"   Organizations: {org_count}")
        print(f"   Projects: {project_count}")
        print(f"   Carbon zones: {zone_count}")
        
        if org_count > 0 and project_count > 0 and zone_count > 0:
            print("✅ Sample data loaded")
            return True
        else:
            print("⚠️  Some sample data missing")
            return False
            
        db.close()
        
    except Exception as e:
        print(f"❌ Sample data check failed: {e}")
        return False


async def test_carbon_service():
    """Test carbon intensity service."""
    print("\nTesting carbon intensity service...")
    try:
        from database import SessionLocal
        from services.carbon_intensity_service import carbon_intensity_service
        from datetime import datetime
        
        db = SessionLocal()
        
        # Test with static data (should always work)
        result = await carbon_intensity_service.get_carbon_intensity(
            db, "DE", datetime.now()
        )
        
        print(f"   Zone: {result['zone']}")
        print(f"   Intensity: {result['carbon_intensity_g_per_kwh']} gCO2/kWh")
        print(f"   Source: {result['source']}")
        
        print("✅ Carbon intensity service working")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Carbon service test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 50)
    print("ECO GEN AI Backend - Setup Verification")
    print("=" * 50)
    
    results = []
    
    results.append(test_imports())
    results.append(test_database_connection())
    
    if results[-1]:  # Only test tables if DB connection works
        results.append(test_tables_exist())
        results.append(test_timescaledb())
        results.append(test_sample_data())
        
        # Test async service
        try:
            asyncio.run(test_carbon_service())
        except Exception as e:
            print(f"❌ Async test failed: {e}")
            results.append(False)
    
    print("\n" + "=" * 50)
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"✅ ALL TESTS PASSED ({passed}/{total})")
        print("\n🚀 Backend is ready! Start with: python main.py")
        return 0
    else:
        print(f"⚠️  SOME TESTS FAILED ({passed}/{total} passed)")
        print("\n📝 Check the errors above and fix before starting backend")
        return 1


if __name__ == "__main__":
    sys.exit(main())

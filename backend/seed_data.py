"""
Seed script to populate database with realistic test data.
Run with: python -m backend.seed_data
"""
import sys
import os

# Load .env file before importing settings
from dotenv import load_dotenv
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(env_path)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timedelta
import random
import hashlib
import secrets
from passlib.context import CryptContext

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.config import settings
from backend.models.sql_models import (
    Base, Organization, Project, Run, Emission, APIKey
)
from backend.models.extended_models import (
    User, Alert, Recommendation, ModelBenchmark
)

# Use same password context as auth_utils.py (argon2)
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

def hash_password(password: str) -> str:
    """Hash a password using argon2 (same as auth_utils.py)."""
    return pwd_context.hash(password)

# Create engine and session
engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine)

def seed_database():
    """Seed database with realistic test data."""
    db = SessionLocal()
    
    try:
        print("🌱 Starting database seed...")
        
        # Clear existing data (optional - comment out if you want to keep existing)
        print("  Clearing existing data...")
        db.query(Emission).delete()
        db.query(Run).delete()
        db.query(Alert).delete()
        db.query(Recommendation).delete()
        db.query(APIKey).delete()
        db.query(Project).delete()
        db.query(User).delete()
        db.query(Organization).delete()
        db.query(ModelBenchmark).delete()
        db.commit()
        
        # ==================== ORGANIZATIONS ====================
        print("  Creating organizations...")
        orgs = [
            Organization(
                name="Allianz Technology",
                region="Global",
            ),
            Organization(
                name="GreenTech Solutions",
                region="Europe",
            ),
        ]
        for org in orgs:
            db.add(org)
        db.commit()
        db.refresh(orgs[0])
        db.refresh(orgs[1])
        print(f"    ✓ Created {len(orgs)} organizations")
        
        # ==================== USERS ====================
        print("  Creating users...")
        users = [
            User(
                email="admin@allianz.com",
                password_hash=hash_password("Admin123!"),
                full_name="Anna Schmidt",
                organization_id=orgs[0].id,
                is_active=True,
            ),
            User(
                email="developer@allianz.com",
                password_hash=hash_password("Dev123!"),
                full_name="Marco Weber",
                organization_id=orgs[0].id,
                is_active=True,
            ),
            User(
                email="analyst@greentech.com",
                password_hash=hash_password("Analyst123!"),
                full_name="Sophie Chen",
                organization_id=orgs[1].id,
                is_active=True,
            ),
        ]
        for user in users:
            db.add(user)
        db.commit()
        for u in users:
            db.refresh(u)
        print(f"    ✓ Created {len(users)} users")
        
        # ==================== PROJECTS ====================
        print("  Creating projects...")
        projects_data = [
            {
                "name": "Claims Processing AI",
                "description": "ML model for automated insurance claims classification and fraud detection",
                "business_unit": "Claims Operations",
                "zone": "DE",
                "org": orgs[0],
            },
            {
                "name": "Customer Sentiment Analysis",
                "description": "NLP model analyzing customer feedback across all channels",
                "business_unit": "Customer Experience",
                "zone": "GB",
                "org": orgs[0],
            },
            {
                "name": "Risk Assessment Model",
                "description": "Deep learning model for underwriting risk assessment",
                "business_unit": "Underwriting",
                "zone": "US",
                "org": orgs[0],
            },
            {
                "name": "Document Intelligence",
                "description": "OCR and document classification for policy documents",
                "business_unit": "Operations",
                "zone": "FR",
                "org": orgs[0],
            },
            {
                "name": "Sustainable AI Research",
                "description": "Research on carbon-efficient model architectures",
                "business_unit": "R&D",
                "zone": "CH",
                "org": orgs[1],
            },
        ]
        
        projects = []
        for p in projects_data:
            project = Project(
                name=p["name"],
                description=p["description"],
                business_unit=p["business_unit"],
                zone=p["zone"],
                organization_id=p["org"].id,
            )
            db.add(project)
            projects.append(project)
        db.commit()
        for proj in projects:
            db.refresh(proj)
        print(f"    ✓ Created {len(projects)} projects")
        
        # ==================== MODEL BENCHMARKS ====================
        print("  Creating model benchmarks...")
        models = [
            ("GPT-4", "OpenAI", "GPT", 450, 0.72, 0.03, 25, 48),
            ("GPT-4-Turbo", "OpenAI", "GPT", 380, 0.78, 0.01, 40, 32),
            ("GPT-3.5-Turbo", "OpenAI", "GPT", 120, 0.85, 0.002, 90, 8),
            ("Claude-3-Opus", "Anthropic", "Claude", 400, 0.75, 0.015, 30, 64),
            ("Claude-3-Sonnet", "Anthropic", "Claude", 180, 0.82, 0.003, 60, 16),
            ("Claude-3-Haiku", "Anthropic", "Claude", 80, 0.88, 0.00025, 120, 4),
            ("Gemini-Ultra", "Google", "Gemini", 500, 0.70, 0.02, 20, 80),
            ("Gemini-Pro", "Google", "Gemini", 200, 0.80, 0.005, 50, 24),
            ("Llama-3-70B", "Meta", "Llama", 350, 0.76, 0.0, 35, 70),
            ("Llama-3-8B", "Meta", "Llama", 60, 0.90, 0.0, 100, 8),
            ("Mistral-Large", "Mistral", "Mistral", 280, 0.79, 0.008, 45, 32),
            ("Mistral-7B", "Mistral", "Mistral", 45, 0.92, 0.0, 110, 7),
            ("Cohere-Command-R+", "Cohere", "Command", 220, 0.81, 0.003, 55, 24),
        ]
        
        for m in models:
            benchmark = ModelBenchmark(
                model_name=m[0],
                provider=m[1],
                model_family=m[2],
                avg_power_watts=m[3],
                efficiency_score=m[4],
                cost_per_1k_tokens=m[5],
                tokens_per_second=m[6],
                memory_gb=m[7],
            )
            db.add(benchmark)
        db.commit()
        print(f"    ✓ Created {len(models)} model benchmarks")
        
        # ==================== RUNS & EMISSIONS ====================
        print("  Creating runs and emissions...")
        model_names = ["GPT-4", "GPT-4-Turbo", "GPT-3.5-Turbo", "Claude-3-Sonnet", "Llama-3-70B", "Mistral-Large"]
        zones = ["DE", "GB", "US", "FR", "CH", "IN", "JP", "AU"]
        
        total_runs = 0
        total_emissions = 0
        
        all_runs = []
        
        for project in projects:
            # Each project gets 50-200 runs over the past year
            num_runs = random.randint(50, 200)
            
            for i in range(num_runs):
                # Random date in the past year
                days_ago = random.randint(0, 365)
                run_start = datetime.utcnow() - timedelta(days=days_ago, hours=random.randint(0, 23))
                duration_seconds = random.uniform(10, 3600)  # 10 seconds to 1 hour
                run_end = run_start + timedelta(seconds=duration_seconds)
                
                # Random model and parameters
                model = random.choice(model_names)
                tokens = random.randint(1000, 500000)
                
                # Calculate realistic energy and emissions
                power_watts = {
                    "GPT-4": random.uniform(400, 500),
                    "GPT-4-Turbo": random.uniform(350, 420),
                    "GPT-3.5-Turbo": random.uniform(100, 150),
                    "Claude-3-Sonnet": random.uniform(150, 200),
                    "Llama-3-70B": random.uniform(300, 400),
                    "Mistral-Large": random.uniform(250, 320),
                }[model]
                
                # Energy breakdown by component
                gpu_fraction = random.uniform(0.6, 0.8)
                cpu_fraction = random.uniform(0.15, 0.25)
                ram_fraction = 1 - gpu_fraction - cpu_fraction
                
                total_energy_kwh = (power_watts * duration_seconds) / 3600000  # Convert to kWh
                energy_gpu = total_energy_kwh * gpu_fraction
                energy_cpu = total_energy_kwh * cpu_fraction
                energy_ram = total_energy_kwh * ram_fraction
                
                # Carbon intensity varies by region (gCO2/kWh)
                carbon_intensity_map = {
                    "DE": random.uniform(350, 450),
                    "GB": random.uniform(200, 280),
                    "US": random.uniform(380, 480),
                    "FR": random.uniform(50, 80),  # Nuclear power
                    "CH": random.uniform(30, 50),   # Hydro
                    "IN": random.uniform(650, 750),
                    "JP": random.uniform(450, 550),
                    "AU": random.uniform(550, 650),
                }
                
                zone = project.zone or random.choice(zones)
                carbon_intensity = carbon_intensity_map.get(zone, 400)
                
                # Emissions breakdown
                emissions_gpu = energy_gpu * carbon_intensity
                emissions_cpu = energy_cpu * carbon_intensity
                emissions_ram = energy_ram * carbon_intensity
                emissions_total = emissions_gpu + emissions_cpu + emissions_ram
                
                # Confidence scores
                confidence_gpu = random.uniform(0.75, 0.95)
                confidence_cpu = random.uniform(0.80, 0.95)
                confidence_ram = random.uniform(0.70, 0.90)
                confidence_overall = (confidence_gpu + confidence_cpu + confidence_ram) / 3
                
                # Create Run
                run = Run(
                    project_id=project.id,
                    name=f"{model} - {project.name[:20]} run {i+1}",
                    status="completed" if random.random() > 0.05 else "failed",
                    started_at=run_start,
                    ended_at=run_end,
                    run_metadata={
                        "model_name": model,
                        "tokens_processed": tokens,
                        "duration_seconds": duration_seconds,
                        "zone": zone,
                    },
                )
                db.add(run)
                db.flush()  # Get run.id
                
                # Create Emission linked to Run
                emission = Emission(
                    run_id=run.id,
                    energy_cpu_kwh=energy_cpu,
                    energy_gpu_kwh=energy_gpu,
                    energy_ram_kwh=energy_ram,
                    energy_total_kwh=total_energy_kwh,
                    emissions_cpu_g=emissions_cpu,
                    emissions_gpu_g=emissions_gpu,
                    emissions_ram_g=emissions_ram,
                    emissions_total_g=emissions_total,
                    carbon_intensity_g_per_kwh=carbon_intensity,
                    carbon_source="static",
                    zone=zone,
                    confidence_score=confidence_overall,
                    confidence_cpu=confidence_cpu,
                    confidence_gpu=confidence_gpu,
                    confidence_ram=confidence_ram,
                    computation_method="measured",
                )
                db.add(emission)
                
                all_runs.append(run)
                total_runs += 1
                total_emissions += emissions_total
        
        db.commit()
        print(f"    ✓ Created {total_runs} runs ({total_emissions/1000:.2f} kg CO₂)")
        
        # ==================== API KEYS ====================
        print("  Creating API keys...")
        api_keys_data = []
        for project in projects[:3]:  # First 3 projects get API keys
            key = f"sk_live_{secrets.token_urlsafe(32)}"
            key_hash = hashlib.sha256(key.encode()).hexdigest()
            
            api_key = APIKey(
                project_id=project.id,
                name=f"{project.name} Production Key",
                key_prefix=key[:12],
                key_hash=key_hash,
                is_active=True,
            )
            db.add(api_key)
            api_keys_data.append((project.name, key))
        db.commit()
        print(f"    ✓ Created {len(api_keys_data)} API keys")
        
        # ==================== ALERTS ====================
        print("  Creating alerts...")
        alerts_data = [
            {
                "project": projects[0],
                "alert_type": "emissions_threshold",
                "severity": "warning",
                "title": "Weekly Emissions Limit Approaching",
                "message": "Claims Processing AI has used 85% of its weekly carbon budget (42.5 kg / 50 kg)",
            },
            {
                "project": projects[2],
                "alert_type": "emissions_threshold",
                "severity": "critical",
                "title": "Monthly Emissions Exceeded",
                "message": "Risk Assessment Model exceeded monthly limit by 12%. Consider switching to a more efficient model or region.",
            },
            {
                "project": projects[1],
                "alert_type": "efficiency_drop",
                "severity": "info",
                "title": "Model Efficiency Improvement Available",
                "message": "GPT-3.5-Turbo could reduce emissions by 65% for sentiment analysis tasks with minimal accuracy impact.",
            },
            {
                "project": projects[3],
                "alert_type": "region_suggestion",
                "severity": "info",
                "title": "Greener Region Available",
                "message": "Switching Document Intelligence from FR to CH could reduce emissions by 40% using Swiss hydro power.",
            },
        ]
        
        for a in alerts_data:
            alert = Alert(
                organization_id=a["project"].organization_id,
                project_id=a["project"].id,
                alert_type=a["alert_type"],
                severity=a["severity"],
                title=a["title"],
                message=a["message"],
                is_read=random.choice([True, False]),
                created_at=datetime.utcnow() - timedelta(days=random.randint(0, 7)),
            )
            db.add(alert)
        db.commit()
        print(f"    ✓ Created {len(alerts_data)} alerts")
        
        # ==================== RECOMMENDATIONS ====================
        print("  Creating recommendations...")
        
        # Use sample runs from the created ones
        sample_runs = all_runs[:10] if len(all_runs) >= 10 else all_runs
        recommendations_created = 0
        
        for run in sample_runs[:5]:
            # Get estimated emissions for this run
            estimated_emissions = random.uniform(1.0, 50.0)  # Reasonable emissions in grams
            
            # Create realistic recommendation data
            model_recommendations = [
                {
                    "model": "Claude-3-Haiku",
                    "emissions_reduction_pct": 65,
                    "estimated_emissions_g": estimated_emissions * 0.35,
                    "reason": "Lower energy consumption with similar accuracy"
                },
                {
                    "model": "GPT-3.5-Turbo", 
                    "emissions_reduction_pct": 50,
                    "estimated_emissions_g": estimated_emissions * 0.50,
                    "reason": "Efficient for classification tasks"
                }
            ]
            
            region_recommendations = [
                {
                    "region": "CH",
                    "carbon_intensity": 30,
                    "emissions_reduction_pct": 45,
                    "reason": "Swiss hydro power - very low carbon intensity"
                },
                {
                    "region": "FR",
                    "carbon_intensity": 60,
                    "emissions_reduction_pct": 35,
                    "reason": "French nuclear power grid"
                }
            ]
            
            combined_recommendations = [
                {
                    "model": "Claude-3-Haiku",
                    "region": "CH",
                    "combined_reduction_pct": 80,
                    "reason": "Best combination of efficient model and green region"
                }
            ]
            
            # Get metadata from run
            metadata = run.run_metadata or {}
            current_model = metadata.get("model_name", "GPT-4")
            current_region = metadata.get("zone", "DE")
            
            rec = Recommendation(
                run_id=run.id,
                project_id=run.project_id,
                current_model=current_model,
                current_region=current_region,
                current_emissions_g=estimated_emissions,
                current_cost_usd=random.uniform(0.01, 0.50),
                model_recommendations=model_recommendations,
                region_recommendations=region_recommendations,
                combined_recommendations=combined_recommendations,
                best_emissions_saving_g=estimated_emissions * 0.65,
                best_emissions_saving_pct=65.0,
                best_cost_saving_usd=random.uniform(0.005, 0.25),
                best_cost_saving_pct=40.0,
                annual_emissions_kg=random.uniform(50, 500),
                annual_savings_kg=random.uniform(20, 300),
                trees_equivalent=random.uniform(1, 20),
                confidence_score=random.uniform(0.75, 0.95),
                created_at=datetime.utcnow() - timedelta(days=random.randint(0, 30)),
            )
            db.add(rec)
            recommendations_created += 1
        
        db.commit()
        print(f"    ✓ Created {recommendations_created} recommendations")
        
        # ==================== SUMMARY ====================
        print("\n" + "="*50)
        print("✅ Database seeded successfully!")
        print("="*50)
        print("\n📊 Summary:")
        print(f"   Organizations: {len(orgs)}")
        print(f"   Users: {len(users)}")
        print(f"   Projects: {len(projects)}")
        print(f"   Runs: {total_runs}")
        print(f"   Total Emissions: {total_emissions/1000:.2f} kg CO₂")
        print(f"   Alerts: {len(alerts_data)}")
        print(f"   Recommendations: {recommendations_created}")
        print(f"   Model Benchmarks: {len(models)}")
        
        print("\n🔑 Test Credentials:")
        print("   Email: admin@allianz.com")
        print("   Password: Admin123!")
        print("\n   Email: developer@allianz.com")
        print("   Password: Dev123!")
        
        print("\n🔐 API Keys (save these - shown only once!):")
        for proj_name, key in api_keys_data:
            print(f"   {proj_name}: {key}")
        
        print("\n")
        
    except Exception as e:
        db.rollback()
        print(f"❌ Error seeding database: {e}")
        import traceback
        traceback.print_exc()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()

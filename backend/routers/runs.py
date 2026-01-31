"""
Runs management endpoints.

POST /v1/runs - Create a new run
GET /v1/runs/{run_id} - Get run details
PATCH /v1/runs/{run_id} - Update run status
POST /v1/runs/{run_id}/compute - Trigger emissions computation
GET /v1/runs/{run_id}/emissions - Get computed emissions
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional
from uuid import UUID
from datetime import datetime
import logging
import uuid as uuid_lib

from backend.database import get_db
from backend.models import schemas
from backend.models.sql_models import Project, Run, Emission
from backend.auth import verify_api_key
from backend.services.emissions_service import emissions_service

router = APIRouter(prefix="/v1/runs", tags=["runs"])
logger = logging.getLogger(__name__)


# Carbon intensity by provider/model (gCO2/kWh estimates)
MODEL_POWER_ESTIMATES = {
    # OpenAI models (estimated W per 1K tokens)
    "gpt-4": {"power_w_per_1k_tokens": 0.05, "default_intensity": 400},
    "gpt-4-turbo": {"power_w_per_1k_tokens": 0.04, "default_intensity": 400},
    "gpt-3.5-turbo": {"power_w_per_1k_tokens": 0.01, "default_intensity": 400},
    "gpt-4o": {"power_w_per_1k_tokens": 0.03, "default_intensity": 400},
    # Anthropic
    "claude-3-opus": {"power_w_per_1k_tokens": 0.06, "default_intensity": 350},
    "claude-3-sonnet": {"power_w_per_1k_tokens": 0.03, "default_intensity": 350},
    "claude-3-haiku": {"power_w_per_1k_tokens": 0.01, "default_intensity": 350},
    # Google
    "gemini-pro": {"power_w_per_1k_tokens": 0.03, "default_intensity": 300},
    "gemini-ultra": {"power_w_per_1k_tokens": 0.05, "default_intensity": 300},
    # Default
    "default": {"power_w_per_1k_tokens": 0.03, "default_intensity": 400}
}

# Region carbon intensity (gCO2/kWh)
REGION_INTENSITY = {
    "us-east-1": 380,
    "us-west-2": 350,
    "eu-west-1": 300,
    "eu-central-1": 380,
    "ap-southeast-1": 450,
    "ap-northeast-1": 500,
    "default": 400
}


def calculate_emissions(model_name: str, input_tokens: int, output_tokens: int, region: str = None) -> dict:
    """Calculate carbon emissions for an AI model run."""
    total_tokens = input_tokens + output_tokens
    
    # Get model power estimate
    model_config = MODEL_POWER_ESTIMATES.get(model_name.lower(), MODEL_POWER_ESTIMATES["default"])
    power_w_per_1k = model_config["power_w_per_1k_tokens"]
    
    # Calculate energy (kWh) - assume 1 second per 1K tokens average
    energy_kwh = (total_tokens / 1000) * power_w_per_1k / 1000  # W to kWh
    
    # Get carbon intensity
    carbon_intensity = REGION_INTENSITY.get(region, REGION_INTENSITY["default"]) if region else model_config["default_intensity"]
    
    # Calculate emissions (gCO2)
    emissions_g = energy_kwh * carbon_intensity
    
    return {
        "energy_kwh": energy_kwh,
        "emissions_g": emissions_g,
        "carbon_intensity": carbon_intensity,
        "total_tokens": total_tokens
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_run(
    run_data: schemas.RunCreate,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Create a new run and calculate carbon emissions.
    
    For AI model tracking, include:
    - model_name: "gpt-4", "claude-3-opus", etc.
    - provider: "openai", "anthropic", "google"
    - input_tokens: Number of input tokens
    - output_tokens: Number of output tokens
    - region: AWS/cloud region (e.g., "us-east-1")
    
    Returns run details with calculated carbon emissions.
    """
    # Build metadata
    metadata = run_data.run_metadata or {}
    if run_data.model_name:
        metadata["model_name"] = run_data.model_name
    if run_data.provider:
        metadata["provider"] = run_data.provider
    if run_data.input_tokens:
        metadata["input_tokens"] = run_data.input_tokens
    if run_data.output_tokens:
        metadata["output_tokens"] = run_data.output_tokens
    if run_data.request_type:
        metadata["request_type"] = run_data.request_type
    if run_data.region:
        metadata["region"] = run_data.region
    
    # Create run
    run = Run(
        id=uuid_lib.uuid4(),
        project_id=project.id,
        name=run_data.name or f"{run_data.model_name or 'AI'} run",
        host_id=run_data.host_id,
        run_metadata=metadata,
        status="completed",
        started_at=datetime.utcnow(),
        ended_at=datetime.utcnow()
    )
    
    db.add(run)
    db.flush()  # Get the run ID
    
    # Calculate emissions if model details provided
    emission_data = None
    if run_data.model_name and run_data.input_tokens is not None and run_data.output_tokens is not None:
        calc = calculate_emissions(
            run_data.model_name,
            run_data.input_tokens,
            run_data.output_tokens,
            run_data.region
        )
        
        # Create emission record
        emission = Emission(
            id=uuid_lib.uuid4(),
            run_id=run.id,
            energy_total_kwh=calc["energy_kwh"],
            emissions_total_g=calc["emissions_g"],
            carbon_intensity_g_per_kwh=calc["carbon_intensity"],
            carbon_source="estimated",
            zone=run_data.region or "default",
            confidence_score=0.7,
            model_version="v1.0",
            computation_method="token_based_estimate",
            computed_at=datetime.utcnow()
        )
        
        db.add(emission)
        emission_data = {
            "carbon_grams": round(calc["emissions_g"], 4),
            "energy_kwh": round(calc["energy_kwh"], 6),
            "carbon_intensity_g_kwh": calc["carbon_intensity"],
            "total_tokens": calc["total_tokens"]
        }
        
        logger.info(f"Calculated emissions for run {run.id}: {calc['emissions_g']:.4f}g CO2")
    
    db.commit()
    db.refresh(run)
    
    logger.info(f"Created run {run.id} for project {project.id}")
    
    return {
        "id": str(run.id),
        "project_id": str(run.project_id),
        "name": run.name,
        "status": run.status,
        "model_name": run_data.model_name,
        "provider": run_data.provider,
        "input_tokens": run_data.input_tokens,
        "output_tokens": run_data.output_tokens,
        "region": run_data.region,
        "emissions": emission_data,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "ended_at": run.ended_at.isoformat() if run.ended_at else None,
        "created_at": run.created_at.isoformat() if run.created_at else None
    }


@router.get("/{run_id}", response_model=schemas.RunResponse)
async def get_run(
    run_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """Get run details."""
    run = db.query(Run).filter(
        Run.id == run_id,
        Run.project_id == project.id
    ).first()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id} not found"
        )
    
    return run


@router.patch("/{run_id}", response_model=schemas.RunResponse)
async def update_run(
    run_id: UUID,
    run_update: schemas.RunUpdate,
    background_tasks: BackgroundTasks,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Update run status.
    
    When status is set to "completed", emissions computation can be triggered.
    
    Request Body:
    ```json
    {
        "status": "completed",
        "ended_at": "2026-01-29T12:30:00Z"
    }
    ```
    """
    run = db.query(Run).filter(
        Run.id == run_id,
        Run.project_id == project.id
    ).first()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id} not found"
        )
    
    # Update fields
    run.status = run_update.status
    if run_update.ended_at:
        run.ended_at = run_update.ended_at
    if run_update.run_metadata:
        run.run_metadata = {**(run.run_metadata or {}), **run_update.run_metadata}
    
    db.commit()
    db.refresh(run)
    
    # Auto-compute emissions when run completes
    if run.status == "completed":
        logger.info(f"Run {run_id} completed, scheduling emissions computation")
        background_tasks.add_task(compute_emissions_background, db, run_id)
    
    return run


@router.post("/{run_id}/compute", response_model=schemas.EmissionResponse)
async def compute_emissions(
    run_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Manually trigger emissions computation for a run.
    
    This is typically done automatically when a run completes,
    but can be manually triggered to recompute emissions.
    """
    run = db.query(Run).filter(
        Run.id == run_id,
        Run.project_id == project.id
    ).first()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id} not found"
        )
    
    logger.info(f"Computing emissions for run {run_id}")
    
    try:
        emission = await emissions_service.compute_emissions_for_run(db, run_id)
        return emission
    except Exception as e:
        logger.error(f"Failed to compute emissions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Emissions computation failed: {str(e)}"
        )


@router.get("/{run_id}/emissions", response_model=schemas.EmissionResponse)
async def get_emissions(
    run_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """Get computed emissions for a run."""
    run = db.query(Run).filter(
        Run.id == run_id,
        Run.project_id == project.id
    ).first()
    
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run {run_id} not found"
        )
    
    emission = db.query(Emission).filter(Emission.run_id == run_id).first()
    
    if not emission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Emissions not yet computed for run {run_id}"
        )
    
    return emission


@router.get("", response_model=list[schemas.RunWithEmissions])
async def list_runs(
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db),
    limit: int = 100,
    offset: int = 0,
    status: Optional[str] = None
):
    """
    List runs for the authenticated project.
    
    Query Parameters:
    - limit: Maximum number of runs to return (default: 100)
    - offset: Pagination offset (default: 0)
    - status: Filter by status (running, completed, failed)
    """
    query = db.query(Run).filter(Run.project_id == project.id)
    
    if status:
        query = query.filter(Run.status == status)
    
    runs = query.order_by(Run.started_at.desc()).limit(limit).offset(offset).all()
    
    # Include emissions if available
    result = []
    for run in runs:
        emission = db.query(Emission).filter(Emission.run_id == run.id).first()
        result.append({
            "run": run,
            "emissions": emission
        })
    
    return result


async def compute_emissions_background(db: Session, run_id: UUID):
    """Background task to compute emissions."""
    try:
        await emissions_service.compute_emissions_for_run(db, run_id)
        logger.info(f"Background emissions computation completed for run {run_id}")
    except Exception as e:
        logger.error(f"Background emissions computation failed for run {run_id}: {e}")

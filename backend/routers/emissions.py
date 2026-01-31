"""
Emissions API endpoints.

GET /v1/emissions - List emissions for a project
GET /v1/emissions/export - Export emissions data
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional, List
from datetime import datetime, date
from pydantic import BaseModel
import uuid
import csv
import io
import json
import logging

from backend.database import get_db
from backend.models.sql_models import Project, Run, Emission
from backend.auth import verify_api_key

router = APIRouter(prefix="/v1/emissions", tags=["emissions"])
logger = logging.getLogger(__name__)


class EmissionResponse(BaseModel):
    id: str
    run_id: str
    carbon_grams: float
    energy_kwh: float
    energy_cpu_kwh: Optional[float] = None
    energy_gpu_kwh: Optional[float] = None
    energy_ram_kwh: Optional[float] = None
    carbon_intensity: Optional[float] = None
    zone: Optional[str] = None
    model_name: Optional[str] = None
    provider: Optional[str] = None
    region: Optional[str] = None
    computed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class EmissionsSummary(BaseModel):
    total_emissions_kg: float
    total_energy_kwh: float
    total_runs: int
    avg_emissions_per_run_g: float
    emissions: List[EmissionResponse]


@router.get("", response_model=EmissionsSummary)
async def get_emissions(
    project_id: str = Query(..., description="Project ID to get emissions for"),
    start_date: Optional[date] = Query(None, description="Filter from date"),
    end_date: Optional[date] = Query(None, description="Filter to date"),
    model_name: Optional[str] = Query(None, description="Filter by model"),
    limit: int = Query(100, le=1000),
    offset: int = Query(0),
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Get emissions data for a project.
    
    Returns a summary with total emissions and individual emission records.
    """
    try:
        proj_uuid = uuid.UUID(project_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid project ID format"
        )
    
    # Base query - join runs to get emissions for the project
    query = db.query(Emission).join(Run).filter(Run.project_id == proj_uuid)
    
    # Apply filters
    if start_date:
        query = query.filter(Emission.computed_at >= datetime.combine(start_date, datetime.min.time()))
    if end_date:
        query = query.filter(Emission.computed_at <= datetime.combine(end_date, datetime.max.time()))
    
    # Get total count
    total_runs = query.count()
    
    # Get aggregates
    totals = db.query(
        func.coalesce(func.sum(Emission.emissions_total_g), 0).label('total_carbon'),
        func.coalesce(func.sum(Emission.energy_total_kwh), 0).label('total_energy')
    ).join(Run).filter(Run.project_id == proj_uuid).first()
    
    total_carbon_g = float(totals.total_carbon) if totals.total_carbon else 0
    total_energy = float(totals.total_energy) if totals.total_energy else 0
    
    # Get paginated results
    emissions = query.order_by(Emission.computed_at.desc()).offset(offset).limit(limit).all()
    
    emission_list = []
    for e in emissions:
        run = db.query(Run).filter(Run.id == e.run_id).first()
        emission_list.append(EmissionResponse(
            id=str(e.id),
            run_id=str(e.run_id),
            carbon_grams=float(e.emissions_total_g) if e.emissions_total_g else 0,
            energy_kwh=float(e.energy_total_kwh) if e.energy_total_kwh else 0,
            energy_cpu_kwh=float(e.energy_cpu_kwh) if e.energy_cpu_kwh else 0,
            energy_gpu_kwh=float(e.energy_gpu_kwh) if e.energy_gpu_kwh else 0,
            energy_ram_kwh=float(e.energy_ram_kwh) if e.energy_ram_kwh else 0,
            carbon_intensity=float(e.carbon_intensity_g_per_kwh) if e.carbon_intensity_g_per_kwh else None,
            zone=e.zone,
            model_name=run.run_metadata.get('model_name') if run and run.run_metadata else None,
            provider=run.run_metadata.get('provider') if run and run.run_metadata else None,
            region=run.run_metadata.get('region') if run and run.run_metadata else None,
            computed_at=e.computed_at
        ))
    
    return EmissionsSummary(
        total_emissions_kg=total_carbon_g / 1000,
        total_energy_kwh=total_energy,
        total_runs=total_runs,
        avg_emissions_per_run_g=total_carbon_g / total_runs if total_runs > 0 else 0,
        emissions=emission_list
    )


@router.get("/export")
async def export_emissions(
    project_id: str = Query(..., description="Project ID"),
    format: str = Query("csv", description="Export format: csv or json"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Export emissions data as CSV or JSON.
    """
    try:
        proj_uuid = uuid.UUID(project_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid project ID format"
        )
    
    # Query emissions
    query = db.query(Emission).join(Run).filter(Run.project_id == proj_uuid)
    
    if start_date:
        query = query.filter(Emission.computed_at >= datetime.combine(start_date, datetime.min.time()))
    if end_date:
        query = query.filter(Emission.computed_at <= datetime.combine(end_date, datetime.max.time()))
    
    emissions = query.order_by(Emission.computed_at.desc()).all()
    
    if format.lower() == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['id', 'run_id', 'emissions_total_g', 'energy_total_kwh', 'carbon_intensity', 'zone', 'computed_at'])
        
        for e in emissions:
            writer.writerow([
                str(e.id),
                str(e.run_id),
                e.emissions_total_g,
                e.energy_total_kwh,
                e.carbon_intensity_g_per_kwh,
                e.zone,
                e.computed_at.isoformat() if e.computed_at else None
            ])
        
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=emissions_{project_id}.csv"}
        )
    
    elif format.lower() == "json":
        data = [
            {
                "id": str(e.id),
                "run_id": str(e.run_id),
                "emissions_total_g": float(e.emissions_total_g) if e.emissions_total_g else 0,
                "energy_total_kwh": float(e.energy_total_kwh) if e.energy_total_kwh else 0,
                "carbon_intensity": float(e.carbon_intensity_g_per_kwh) if e.carbon_intensity_g_per_kwh else None,
                "zone": e.zone,
                "computed_at": e.computed_at.isoformat() if e.computed_at else None
            }
            for e in emissions
        ]
        
        return StreamingResponse(
            iter([json.dumps(data, indent=2)]),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=emissions_{project_id}.json"}
        )
    
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid format. Use 'csv' or 'json'"
        )

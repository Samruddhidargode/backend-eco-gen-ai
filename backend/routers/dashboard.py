"""
Dashboard and analytics endpoints.

GET /v1/dashboard/summary - High-level metrics
GET /v1/dashboard/projects - Project summaries
GET /v1/dashboard/trends - Emissions over time
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
from datetime import datetime, timedelta
from uuid import UUID

from backend.database import get_db
from backend.models import schemas
from backend.models.sql_models import Project, Run, Emission
from backend.auth import optional_verify_api_key
from backend.services.emissions_service import emissions_service

router = APIRouter(prefix="/v1/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=schemas.DashboardSummary)
async def get_dashboard_summary(
    project: Optional[Project] = Depends(optional_verify_api_key),
    db: Session = Depends(get_db),
    days: int = Query(30, description="Number of days to include in summary")
):
    """
    Get high-level dashboard metrics.
    
    Returns aggregated statistics including:
    - Total emissions and energy
    - Number of runs and projects
    - Relatable impact metrics (trees, km driven, etc.)
    - Emissions trend over time
    - Component breakdown
    
    If authenticated, returns data for specific project.
    Otherwise, returns organization-wide data (if authorized).
    """
    # Build base query
    query = db.query(
        func.sum(Emission.emissions_total_g).label('total_emissions_g'),
        func.sum(Emission.energy_total_kwh).label('total_energy_kwh'),
        func.count(Emission.id).label('total_runs'),
        func.avg(Emission.confidence_score).label('avg_confidence'),
        func.sum(Emission.emissions_cpu_g).label('cpu_emissions'),
        func.sum(Emission.emissions_gpu_g).label('gpu_emissions'),
        func.sum(Emission.emissions_ram_g).label('ram_emissions'),
        func.avg(Emission.confidence_cpu).label('avg_conf_cpu'),
        func.avg(Emission.confidence_gpu).label('avg_conf_gpu'),
        func.avg(Emission.confidence_ram).label('avg_conf_ram'),
    ).join(Run, Emission.run_id == Run.id)
    
    # Filter by project if authenticated
    if project:
        query = query.filter(Run.project_id == project.id)
    
    # Filter by date range
    cutoff_date = datetime.now() - timedelta(days=days)
    query = query.filter(Run.started_at >= cutoff_date)
    
    result = query.first()
    
    # Extract values
    total_emissions_g = result.total_emissions_g or 0.0
    total_energy_kwh = result.total_energy_kwh or 0.0
    total_runs = result.total_runs or 0
    avg_confidence = result.avg_confidence or 0.0
    
    # Convert to kg
    total_emissions_kg = total_emissions_g / 1000.0
    
    # Compute relatable metrics
    relatable = emissions_service.compute_relatable_metrics(total_emissions_g)
    
    # Get emissions trend (daily)
    trend = _get_emissions_trend(db, project, days)
    
    # Component breakdown
    component_breakdown = schemas.ComponentBreakdown(
        cpu_emissions_g=result.cpu_emissions or 0.0,
        gpu_emissions_g=result.gpu_emissions or 0.0,
        ram_emissions_g=result.ram_emissions or 0.0,
        cpu_confidence=result.avg_conf_cpu,
        gpu_confidence=result.avg_conf_gpu,
        ram_confidence=result.avg_conf_ram
    )
    
    # Count active projects
    active_projects_query = db.query(func.count(func.distinct(Run.project_id)))
    if project:
        active_projects_query = active_projects_query.filter(Run.project_id == project.id)
    active_projects = active_projects_query.scalar() or 0
    
    return schemas.DashboardSummary(
        total_emissions_kg=round(total_emissions_kg, 3),
        total_energy_kwh=round(total_energy_kwh, 3),
        total_runs=total_runs,
        active_projects=active_projects,
        avg_confidence=round(avg_confidence, 2) if avg_confidence else None,
        equivalent_trees_planted=relatable['trees_planted'],
        equivalent_km_driven=relatable['km_driven'],
        equivalent_homes_monthly=relatable['homes_monthly'],
        emissions_trend=trend,
        component_breakdown=component_breakdown
    )


@router.get("/projects", response_model=List[schemas.ProjectSummary])
async def get_project_summaries(
    db: Session = Depends(get_db),
    limit: int = 50
):
    """
    Get summary statistics for all projects.
    
    Returns list of projects with:
    - Total runs
    - Total emissions and energy
    - Average confidence
    - Last run timestamp
    """
    # Use the view created in database setup
    results = db.execute("""
        SELECT * FROM project_emissions_summary
        ORDER BY total_emissions_g DESC NULLS LAST
        LIMIT :limit
    """, {"limit": limit}).fetchall()
    
    summaries = []
    for row in results:
        project = db.query(Project).filter(Project.id == row.project_id).first()
        if project:
            summaries.append(schemas.ProjectSummary(
                project=project,
                total_runs=row.total_runs or 0,
                total_energy_kwh=row.total_energy_kwh or 0.0,
                total_emissions_g=row.total_emissions_g or 0.0,
                avg_confidence=row.avg_confidence,
                last_run_at=row.last_run_at
            ))
    
    return summaries


@router.get("/trends")
async def get_emissions_trends(
    project_id: Optional[UUID] = None,
    days: int = 30,
    db: Session = Depends(get_db)
):
    """
    Get emissions trends over time.
    
    Returns time-series data for charting.
    """
    return _get_emissions_trend(db, None if not project_id else 
                                 db.query(Project).filter(Project.id == project_id).first(), 
                                 days)


@router.get("/emissions-by-model")
async def get_emissions_by_model(
    project: Optional[Project] = Depends(optional_verify_api_key),
    db: Session = Depends(get_db),
    days: int = Query(30, description="Number of days to include")
):
    """
    Get emissions breakdown by AI model.
    
    Shows which models are producing the most emissions.
    """
    cutoff_date = datetime.now() - timedelta(days=days)
    
    # Extract model_name from JSONB metadata field
    model_name_col = Run.run_metadata['model_name'].astext.label('model_name')
    
    query = db.query(
        model_name_col,
        func.count(Run.id).label('total_runs'),
        func.sum(Emission.emissions_total_g).label('total_emissions_g')
    ).join(Emission, Run.id == Emission.run_id).filter(
        Run.started_at >= cutoff_date
    )
    
    if project:
        query = query.filter(Run.project_id == project.id)
    
    query = query.group_by(model_name_col).order_by(desc('total_emissions_g'))
    
    results = query.all()
    total_emissions = sum(row.total_emissions_g or 0 for row in results)
    
    breakdown = []
    for row in results:
        emissions = row.total_emissions_g or 0
        percentage = (emissions / total_emissions * 100) if total_emissions > 0 else 0
        breakdown.append({
            "model_name": row.model_name or "unknown",
            "total_runs": row.total_runs,
            "total_emissions_g": round(emissions, 2),
            "percentage": round(percentage, 2)
        })
    
    return {"breakdown": breakdown, "total_emissions_g": round(total_emissions, 2)}


@router.get("/emissions-by-region")
async def get_emissions_by_region(
    project: Optional[Project] = Depends(optional_verify_api_key),
    db: Session = Depends(get_db),
    days: int = Query(30, description="Number of days to include")
):
    """
    Get emissions breakdown by cloud region.
    
    Shows which regions are producing the most emissions.
    """
    cutoff_date = datetime.now() - timedelta(days=days)
    
    # Extract region from JSONB metadata field
    region_col = Run.run_metadata['region'].astext.label('region')
    
    query = db.query(
        region_col,
        func.count(Run.id).label('total_runs'),
        func.sum(Emission.emissions_total_g).label('total_emissions_g')
    ).join(Emission, Run.id == Emission.run_id).filter(
        Run.started_at >= cutoff_date
    )
    
    if project:
        query = query.filter(Run.project_id == project.id)
    
    query = query.group_by(region_col).order_by(desc('total_emissions_g'))
    
    results = query.all()
    total_emissions = sum(row.total_emissions_g or 0 for row in results)
    
    breakdown = []
    for row in results:
        emissions = row.total_emissions_g or 0
        percentage = (emissions / total_emissions * 100) if total_emissions > 0 else 0
        breakdown.append({
            "region": row.region or "unknown",
            "total_runs": row.total_runs,
            "total_emissions_g": round(emissions, 2),
            "percentage": round(percentage, 2)
        })
    
    return {"breakdown": breakdown, "total_emissions_g": round(total_emissions, 2)}


def _get_emissions_trend(
    db: Session,
    project: Optional[Project],
    days: int
) -> List[schemas.EmissionsTrend]:
    """Helper to compute emissions trend."""
    cutoff_date = datetime.now() - timedelta(days=days)
    
    query = db.query(
        func.date_trunc('day', Run.started_at).label('day'),
        func.sum(Emission.emissions_total_g).label('emissions'),
        func.avg(Emission.confidence_score).label('confidence')
    ).join(Run, Emission.run_id == Run.id).filter(
        Run.started_at >= cutoff_date
    )
    
    if project:
        query = query.filter(Run.project_id == project.id)
    
    query = query.group_by('day').order_by('day')
    
    results = query.all()
    
    return [
        schemas.EmissionsTrend(
            timestamp=row.day,
            emissions_g=row.emissions or 0.0,
            confidence=row.confidence
        )
        for row in results
    ]


@router.get("/timeline")
async def get_emissions_timeline(
    project_id: Optional[str] = Query(None, description="Project ID to filter by"),
    period: str = Query("day", description="Aggregation period: day, week, or month"),
    days: int = Query(30, description="Number of days to include"),
    project: Optional[Project] = Depends(optional_verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Get emissions timeline data aggregated by day, week, or month.
    
    Returns time series data for charting emissions over time.
    """
    cutoff_date = datetime.now() - timedelta(days=days)
    
    # Determine the truncation period
    if period == "week":
        trunc_period = 'week'
    elif period == "month":
        trunc_period = 'month'
    else:
        trunc_period = 'day'
    
    query = db.query(
        func.date_trunc(trunc_period, Run.started_at).label('period'),
        func.count(Run.id).label('total_runs'),
        func.sum(Emission.emissions_total_g).label('total_emissions_g'),
        func.sum(Emission.energy_total_kwh).label('total_energy_kwh'),
        func.avg(Emission.carbon_intensity_g_per_kwh).label('avg_carbon_intensity')
    ).join(Emission, Run.id == Emission.run_id).filter(
        Run.started_at >= cutoff_date
    )
    
    # Filter by project if provided
    if project_id:
        try:
            from uuid import UUID as PyUUID
            proj_uuid = PyUUID(project_id)
            query = query.filter(Run.project_id == proj_uuid)
        except ValueError:
            pass
    elif project:
        query = query.filter(Run.project_id == project.id)
    
    query = query.group_by('period').order_by('period')
    
    results = query.all()
    
    timeline = []
    for row in results:
        timeline.append({
            "period": row.period.isoformat() if row.period else None,
            "total_runs": row.total_runs or 0,
            "total_emissions_g": round(float(row.total_emissions_g or 0), 2),
            "total_emissions_kg": round(float(row.total_emissions_g or 0) / 1000, 4),
            "total_energy_kwh": round(float(row.total_energy_kwh or 0), 6),
            "avg_carbon_intensity": round(float(row.avg_carbon_intensity or 0), 2)
        })
    
    # Calculate totals
    total_emissions = sum(t["total_emissions_g"] for t in timeline)
    total_runs = sum(t["total_runs"] for t in timeline)
    total_energy = sum(t["total_energy_kwh"] for t in timeline)
    
    return {
        "period": period,
        "days": days,
        "timeline": timeline,
        "totals": {
            "total_emissions_g": round(total_emissions, 2),
            "total_emissions_kg": round(total_emissions / 1000, 4),
            "total_runs": total_runs,
            "total_energy_kwh": round(total_energy, 6)
        }
    }

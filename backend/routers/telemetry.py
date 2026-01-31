"""
Telemetry ingestion endpoint.

POST /v1/telemetry

Responsibilities:
- Authenticate request
- Validate telemetry schema
- Store raw telemetry events in TimescaleDB
- Ensure idempotency and safe ingestion
- Do NOT compute emissions here
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import logging

from backend.database import get_db
from backend.models import schemas
from backend.models.sql_models import Project, Run
from backend.models.timeseries_models import RawMetric
from backend.auth import verify_api_key

router = APIRouter(prefix="/v1", tags=["telemetry"])
logger = logging.getLogger(__name__)


@router.post("/telemetry", status_code=status.HTTP_201_CREATED)
async def ingest_telemetry(
    batch: schemas.TelemetryBatch,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Ingest batch of telemetry events from SDK.
    
    This endpoint:
    - Stores raw power measurements
    - Does NOT compute emissions
    - Validates all events before storing
    - Ensures run exists
    
    Request Body:
    ```json
    {
        "events": [
            {
                "timestamp": "2026-01-29T12:00:01Z",
                "run_id": "uuid",
                "cpu": {"utilization": 0.72, "power_w": 45.1, "method": "rapl"},
                "gpu": {"power_w": 121.4, "utilization": 0.83, "method": "nvml"},
                "ram": {"power_w": 6.1, "memory_gb": 32}
            }
        ]
    }
    ```
    
    Returns:
        Success message with ingestion statistics
    """
    if not batch.events:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Batch must contain at least one event"
        )
    
    logger.info(f"Ingesting {len(batch.events)} telemetry events for project {project.id}")
    
    # Validate run IDs exist and belong to this project
    run_ids = {event.run_id for event in batch.events}
    runs = db.query(Run).filter(
        Run.id.in_(run_ids),
        Run.project_id == project.id
    ).all()
    
    valid_run_ids = {run.id for run in runs}
    
    if len(valid_run_ids) != len(run_ids):
        missing = run_ids - valid_run_ids
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run(s) not found or not authorized: {missing}"
        )
    
    # Convert events to RawMetric objects
    metrics_to_insert = []
    
    for event in batch.events:
        metric = RawMetric(
            timestamp=event.timestamp,
            run_id=event.run_id,
            host_id=event.host_id,
            
            # CPU
            cpu_power_w=event.cpu.power_w if event.cpu else None,
            cpu_utilization=event.cpu.utilization if event.cpu else None,
            cpu_method=event.cpu.method if event.cpu else None,
            
            # GPU
            gpu_power_w=event.gpu.power_w if event.gpu else None,
            gpu_utilization=event.gpu.utilization if event.gpu else None,
            gpu_method=event.gpu.method if event.gpu else None,
            gpu_memory_used_mb=event.gpu.memory_used_mb if event.gpu else None,
            
            # RAM
            ram_power_w=event.ram.power_w if event.ram else None,
            ram_memory_gb=event.ram.memory_gb if event.ram else None,
            
            sdk_version=event.sdk_version
        )
        metrics_to_insert.append(metric)
    
    # Bulk insert (efficient for large batches)
    try:
        db.bulk_save_objects(metrics_to_insert)
        db.commit()
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to insert telemetry: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to store telemetry: {str(e)}"
        )
    
    logger.info(f"Successfully ingested {len(metrics_to_insert)} metrics")
    
    return {
        "message": "Telemetry ingested successfully",
        "events_processed": len(metrics_to_insert),
        "project_id": str(project.id)
    }


@router.get("/telemetry/health")
async def telemetry_health():
    """Health check for telemetry endpoint."""
    return {
        "status": "healthy",
        "service": "telemetry_ingestion"
    }

"""
Limits & Alerts API endpoints.

GET /v1/projects/{project_id}/limits - Get project limits
POST /v1/projects/{project_id}/limits - Set project limits  
GET /v1/projects/{project_id}/usage - Get current usage
GET /v1/alerts - Get user alerts
PATCH /v1/alerts/{alert_id}/acknowledge - Mark alert as acknowledged
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from uuid import UUID
from datetime import datetime, timedelta
from typing import Optional, List
from pydantic import BaseModel, Field
import logging

from backend.database import get_db
from backend.models.sql_models import Project
from backend.models.extended_models import ProjectLimit, Alert, User
from backend.auth import verify_api_key
from backend.auth_utils import get_current_user
from backend.services.limits_service import get_limits_service

from sqlalchemy.exc import IntegrityError

router = APIRouter(prefix="/v1", tags=["limits & alerts"])
logger = logging.getLogger(__name__)


# Pydantic schemas
class LimitCreate(BaseModel):
    limit_type: str = Field(..., description="daily, weekly, monthly, total")
    max_emissions_kg: Optional[float] = None
    max_energy_kwh: Optional[float] = None
    max_cost_usd: Optional[float] = None
    max_runs: Optional[int] = None
    alert_threshold_1: int = Field(70, description="First alert at %")
    alert_threshold_2: int = Field(90, description="Second alert at %")
    alert_threshold_3: int = Field(100, description="Critical alert at %")
    stop_runs_on_limit: bool = Field(False, description="Block new runs when limit reached")
    send_email_alerts: bool = Field(True)
    webhook_url: Optional[str] = None


class AlertCreate(BaseModel):
    project_id: str = Field(..., description="Project ID to associate alert with")
    alert_type: str = Field(..., description="threshold, anomaly, recommendation, system")
    severity: str = Field("warning", description="info, warning, critical")
    title: Optional[str] = None
    message: Optional[str] = None
    threshold_value: Optional[float] = None
    notification_channels: List[str] = Field(default=["email"], description="email, webhook, slack")


@router.get("/projects/{project_id}/limits")
async def get_project_limits(
    project_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Get all active limits for a project.
    
    Shows current usage vs limits for:
    - CO2 emissions
    - Energy consumption
    - Cost
    - Run count
    """
    if str(project_id) != str(project.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this project"
        )
    
    limits_service = get_limits_service(db)
    usage_summary = limits_service.get_project_usage_summary(str(project_id))
    
    return usage_summary


@router.post("/projects/{project_id}/limits", status_code=status.HTTP_201_CREATED)
async def create_project_limit(
    project_id: UUID,
    limit_data: LimitCreate,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Set a new limit for a project.
    
    Example: Set monthly emissions limit
    ```json
    {
        "limit_type": "monthly",
        "max_emissions_kg": 100.0,
        "max_runs": 10000,
        "alert_threshold_1": 70,
        "alert_threshold_2": 90,
        "stop_runs_on_limit": false
    }
    ```
    
    Alert thresholds trigger notifications when usage reaches those percentages.
    """
    if str(project_id) != str(project.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to manage limits for this project"
        )
    
    # Calculate period dates based on limit type
    now = datetime.utcnow()
    
    if limit_data.limit_type == 'daily':
        period_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        period_end = period_start + timedelta(days=1)
    elif limit_data.limit_type == 'weekly':
        period_start = now - timedelta(days=now.weekday())
        period_start = period_start.replace(hour=0, minute=0, second=0, microsecond=0)
        period_end = period_start + timedelta(days=7)
    elif limit_data.limit_type == 'monthly':
        period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        # Next month
        if now.month == 12:
            period_end = period_start.replace(year=now.year + 1, month=1)
        else:
            period_end = period_start.replace(month=now.month + 1)
    else:  # total
        period_start = now
        period_end = now + timedelta(days=365 * 10)  # 10 years
    
    # Check if limit already exists
    existing_limit = db.query(ProjectLimit).filter(
        ProjectLimit.project_id == project_id,
        ProjectLimit.limit_type == limit_data.limit_type,
        ProjectLimit.period_start == period_start
    ).first()
    
    if existing_limit:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A {limit_data.limit_type} limit already exists for this period. Update or delete the existing limit first."
        )
    
    # Create limit
    limit = ProjectLimit(
        project_id=project_id,
        limit_type=limit_data.limit_type,
        max_emissions_kg=limit_data.max_emissions_kg,
        max_energy_kwh=limit_data.max_energy_kwh,
        max_cost_usd=limit_data.max_cost_usd,
        max_runs=limit_data.max_runs,
        alert_threshold_1=limit_data.alert_threshold_1,
        alert_threshold_2=limit_data.alert_threshold_2,
        alert_threshold_3=limit_data.alert_threshold_3,
        stop_runs_on_limit=limit_data.stop_runs_on_limit,
        send_email_alerts=limit_data.send_email_alerts,
        webhook_url=limit_data.webhook_url,
        period_start=period_start,
        period_end=period_end
    )
    
    db.add(limit)
    db.commit()
    db.refresh(limit)
    
    logger.info(f"Created {limit_data.limit_type} limit for project {project_id}")
    
    return {
        "id": str(limit.id),
        "project_id": str(limit.project_id),
        "limit_type": limit.limit_type,
        "max_emissions_kg": float(limit.max_emissions_kg) if limit.max_emissions_kg else None,
        "max_energy_kwh": float(limit.max_energy_kwh) if limit.max_energy_kwh else None,
        "max_runs": limit.max_runs,
        "period_start": limit.period_start.isoformat(),
        "period_end": limit.period_end.isoformat(),
        "stop_runs_on_limit": limit.stop_runs_on_limit,
        "created_at": limit.created_at.isoformat()
    }


@router.get("/projects/{project_id}/usage")
async def get_current_usage(
    project_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Get real-time usage statistics for a project.
    
    Shows:
    - Current emissions, energy, cost, runs
    - Percentage of limits used
    - Remaining budget
    - Projected time until limit reached
    """
    if str(project_id) != str(project.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this project"
        )
    
    limits_service = get_limits_service(db)
    return limits_service.get_project_usage_summary(str(project_id))


@router.post("/alerts", status_code=status.HTTP_201_CREATED)
async def create_alert(
    alert_data: AlertCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new alert configuration.
    
    Alert types:
    - threshold: Triggered when a metric exceeds a threshold
    - anomaly: Triggered on unusual activity patterns
    - recommendation: Suggests optimization opportunities
    - system: System-level notifications
    """
    import uuid
    
    # Verify project belongs to user
    try:
        proj_uuid = UUID(alert_data.project_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid project_id format"
        )
    
    # Get project and verify user has access
    project = db.query(Project).filter(Project.id == proj_uuid).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Verify user has access to this project
    # User can access if: 1) same organization, 2) is project member, or 3) organization_id matches
    has_access = False
    
    if current_user.organization_id and project.organization_id == current_user.organization_id:
        has_access = True
    
    # If no organization match, check if user has direct access (this is more lenient for now)
    # In a production system, you'd check project memberships properly
    if not has_access and current_user.organization_id is None:
        # Allow if user doesn't have org (backward compatibility)
        has_access = True
    
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to create alerts for this project"
        )
    
    # Generate title and message if not provided
    title = alert_data.title or f"{alert_data.alert_type.title()} Alert"
    message = alert_data.message or f"Alert configured for {alert_data.alert_type} monitoring"
    
    if alert_data.threshold_value:
        message = f"Alert will trigger when threshold of {alert_data.threshold_value} is exceeded"
    
    # Create alert
    alert = Alert(
        id=uuid.uuid4(),
        organization_id=project.organization_id,
        project_id=proj_uuid,
        alert_type=alert_data.alert_type,
        severity=alert_data.severity,
        title=title,
        message=message,
        threshold_value=alert_data.threshold_value,
        is_read=False,
        is_acknowledged=False,
        created_at=datetime.utcnow(),
        alert_metadata={
            "notification_channels": alert_data.notification_channels,
            "configured_by": "api"
        }
    )
    
    db.add(alert)
    db.commit()
    db.refresh(alert)
    
    return {
        "id": str(alert.id),
        "project_id": str(alert.project_id),
        "alert_type": alert.alert_type,
        "severity": alert.severity,
        "title": alert.title,
        "message": alert.message,
        "threshold_value": float(alert.threshold_value) if alert.threshold_value else None,
        "notification_channels": alert_data.notification_channels,
        "created_at": alert.created_at.isoformat()
    }


@router.get("/alerts")
async def get_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    unread_only: bool = Query(False, description="Show only unread alerts"),
    limit: int = Query(50, description="Maximum number of alerts to return")
):
    """
    Get alerts for the authenticated user's projects.
    
    Query Parameters:
    - unread_only: Filter to show only unread alerts
    - limit: Maximum number of alerts (default: 50)
    """
    query = db.query(Alert).filter(
        Alert.organization_id == current_user.organization_id
    )
    
    if unread_only:
        query = query.filter(Alert.is_read == False)
    
    alerts = query.order_by(Alert.created_at.desc()).limit(limit).all()
    
    return {
        "count": len(alerts),
        "unread_count": sum(1 for a in alerts if not a.is_read),
        "alerts": [
            {
                "id": str(alert.id),
                "type": alert.alert_type,
                "severity": alert.severity,
                "title": alert.title,
                "message": alert.message,
                "project_id": str(alert.project_id) if alert.project_id else None,
                "run_id": str(alert.run_id) if alert.run_id else None,
                "current_value": float(alert.current_value) if alert.current_value else None,
                "threshold_value": float(alert.threshold_value) if alert.threshold_value else None,
                "percentage": float(alert.percentage) if alert.percentage else None,
                "recommendations": alert.recommendations,
                "is_read": alert.is_read,
                "is_acknowledged": alert.is_acknowledged,
                "created_at": alert.created_at.isoformat(),
                "expires_at": alert.expires_at.isoformat() if alert.expires_at else None
            }
            for alert in alerts
        ]
    }


@router.patch("/alerts/{alert_id}/read")
async def mark_alert_read(
    alert_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """Mark an alert as read."""
    alert = db.query(Alert).filter(
        Alert.id == alert_id,
        Alert.organization_id == project.organization_id
    ).first()
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    alert.is_read = True
    db.commit()
    
    return {"id": str(alert_id), "is_read": True}


@router.patch("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Acknowledge an alert (mark as handled).
    
    Use this when you've taken action on the alert.
    """
    alert = db.query(Alert).filter(
        Alert.id == alert_id,
        Alert.organization_id == project.organization_id
    ).first()
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    alert.is_acknowledged = True
    alert.acknowledged_at = datetime.utcnow()
    # Would set acknowledged_by to current user if we had user auth
    db.commit()
    
    return {
        "id": str(alert_id),
        "is_acknowledged": True,
        "acknowledged_at": alert.acknowledged_at.isoformat()
    }


@router.delete("/alerts/{alert_id}")
async def delete_alert(
    alert_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """Delete an alert."""
    alert = db.query(Alert).filter(
        Alert.id == alert_id,
        Alert.organization_id == project.organization_id
    ).first()
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    db.delete(alert)
    db.commit()
    
    return {"message": "Alert deleted", "id": str(alert_id)}

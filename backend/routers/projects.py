"""
Projects API endpoints.

POST /v1/projects - Create project
GET /v1/projects - List all projects
GET /v1/projects/{id} - Get project by ID
PUT /v1/projects/{id} - Update project
DELETE /v1/projects/{id} - Delete project
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, date
import uuid
import logging
import io
import csv

from backend.database import get_db
from backend.models.sql_models import Organization, Project, Run, APIKey, Emission
from backend.auth_utils import get_current_user
from backend.models.extended_models import User
import secrets
import hashlib

router = APIRouter(prefix="/v1/projects", tags=["projects"])
logger = logging.getLogger(__name__)

try:
    from reportlab.pdfgen import canvas
except Exception:  # pragma: no cover
    canvas = None


# Pydantic schemas
class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    description: Optional[str] = None
    organization_id: Optional[str] = None
    business_unit: Optional[str] = None
    zone: Optional[str] = "DE"


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = None
    business_unit: Optional[str] = None
    zone: Optional[str] = None


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    organization_id: Optional[str] = None
    business_unit: Optional[str] = None
    zone: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ProjectWithStats(ProjectResponse):
    run_count: int = 0
    total_emissions_kg: float = 0.0


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new project.
    
    Projects are containers for AI runs and emissions tracking.
    Each project can have multiple API keys for authentication.
    """
    # Validate organization if provided
    org_uuid = None
    if project_data.organization_id:
        try:
            org_uuid = uuid.UUID(project_data.organization_id)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid organization ID format"
            )
        
        organization = db.query(Organization).filter(Organization.id == org_uuid).first()
        if not organization:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found"
            )
    elif current_user.organization_id:
        # Use user's organization if not specified
        org_uuid = current_user.organization_id
    
    # Create project
    project = Project(
        id=uuid.uuid4(),
        name=project_data.name,
        description=project_data.description,
        organization_id=org_uuid,
        business_unit=project_data.business_unit,
        zone=project_data.zone or "DE",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    db.add(project)
    db.commit()
    db.refresh(project)
    
    logger.info(f"Project created: {project.name} by user {current_user.email}")
    
    return ProjectResponse(
        id=str(project.id),
        name=project.name,
        description=project.description,
        organization_id=str(project.organization_id) if project.organization_id else None,
        business_unit=project.business_unit,
        zone=project.zone,
        created_at=project.created_at,
        updated_at=project.updated_at
    )


@router.get("", response_model=List[ProjectWithStats])
async def list_projects(
    organization_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all projects.
    
    Optionally filter by organization_id.
    Returns projects with run counts and total emissions.
    """
    query = db.query(Project)
    
    if organization_id:
        try:
            org_uuid = uuid.UUID(organization_id)
            query = query.filter(Project.organization_id == org_uuid)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid organization ID format"
            )
    
    projects = query.offset(skip).limit(limit).all()
    
    result = []
    for project in projects:
        run_count = db.query(Run).filter(Run.project_id == project.id).count()
        
        # Calculate total emissions (simplified - would need emissions table)
        total_emissions = 0.0
        
        result.append(ProjectWithStats(
            id=str(project.id),
            name=project.name,
            description=project.description,
            organization_id=str(project.organization_id) if project.organization_id else None,
            business_unit=project.business_unit,
            zone=project.zone,
            created_at=project.created_at,
            updated_at=project.updated_at,
            run_count=run_count,
            total_emissions_kg=total_emissions
        ))
    
    return result


@router.get("/{project_id}", response_model=ProjectWithStats)
async def get_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get project by ID.
    
    Returns project details with run count and total emissions.
    """
    try:
        proj_uuid = uuid.UUID(project_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid project ID format"
        )
    
    project = db.query(Project).filter(Project.id == proj_uuid).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    run_count = db.query(Run).filter(Run.project_id == project.id).count()
    
    return ProjectWithStats(
        id=str(project.id),
        name=project.name,
        description=project.description,
        organization_id=str(project.organization_id) if project.organization_id else None,
        business_unit=project.business_unit,
        zone=project.zone,
        created_at=project.created_at,
        updated_at=project.updated_at,
        run_count=run_count,
        total_emissions_kg=0.0
    )


@router.get("/{project_id}/esg-report")
async def export_esg_report(
    project_id: str,
    format: str = Query("json", description="json, csv, or pdf"),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Export ESG report for a project.
    
    Returns summary emissions/energy metrics for compliance reporting.
    """
    try:
        proj_uuid = uuid.UUID(project_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid project ID format")

    project = db.query(Project).filter(Project.id == proj_uuid).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    if current_user.organization_id and project.organization_id:
        if str(current_user.organization_id) != str(project.organization_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this project")

    query = db.query(Emission).join(Run).filter(Run.project_id == proj_uuid)

    if start_date:
        query = query.filter(Emission.computed_at >= datetime.combine(start_date, datetime.min.time()))
    if end_date:
        query = query.filter(Emission.computed_at <= datetime.combine(end_date, datetime.max.time()))

    emissions = query.all()

    total_emissions_g = sum(float(e.emissions_total_g or 0) for e in emissions)
    total_energy_kwh = sum(float(e.energy_total_kwh or 0) for e in emissions)
    total_runs = len(emissions)

    report = {
        "project_id": str(project.id),
        "project_name": project.name,
        "period_start": start_date.isoformat() if start_date else None,
        "period_end": end_date.isoformat() if end_date else None,
        "total_emissions_kg": round(total_emissions_g / 1000, 4),
        "total_energy_kwh": round(total_energy_kwh, 4),
        "total_runs": total_runs,
        "generated_at": datetime.utcnow().isoformat()
    }

    fmt = format.lower()
    if fmt == "json":
        return report

    if fmt == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["project_id", "project_name", "period_start", "period_end", "total_emissions_kg", "total_energy_kwh", "total_runs", "generated_at"])
        writer.writerow([
            report["project_id"],
            report["project_name"],
            report["period_start"],
            report["period_end"],
            report["total_emissions_kg"],
            report["total_energy_kwh"],
            report["total_runs"],
            report["generated_at"]
        ])
        output.seek(0)
        return StreamingResponse(
            output,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=esg-report-{project_id}.csv"}
        )

    if fmt == "pdf":
        if canvas is None:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="PDF export unavailable. Install reportlab.")

        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer)
        pdf.setTitle("ESG Report")
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(50, 800, "ECO GEN AI - ESG Report")
        pdf.setFont("Helvetica", 12)
        pdf.drawString(50, 770, f"Project: {project.name}")
        pdf.drawString(50, 750, f"Project ID: {project.id}")
        pdf.drawString(50, 730, f"Period: {report['period_start'] or 'N/A'} to {report['period_end'] or 'N/A'}")
        pdf.drawString(50, 700, f"Total Emissions: {report['total_emissions_kg']} kg CO2")
        pdf.drawString(50, 680, f"Total Energy: {report['total_energy_kwh']} kWh")
        pdf.drawString(50, 660, f"Total Runs: {report['total_runs']}")
        pdf.drawString(50, 640, f"Generated: {report['generated_at']}")
        pdf.showPage()
        pdf.save()

        buffer.seek(0)
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=esg-report-{project_id}.pdf"}
        )

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid format. Use json, csv, or pdf")


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    project_data: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update project details.
    
    Only provided fields will be updated.
    """
    try:
        proj_uuid = uuid.UUID(project_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid project ID format"
        )
    
    project = db.query(Project).filter(Project.id == proj_uuid).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Update fields if provided
    if project_data.name is not None:
        project.name = project_data.name
    if project_data.description is not None:
        project.description = project_data.description
    if project_data.business_unit is not None:
        project.business_unit = project_data.business_unit
    if project_data.zone is not None:
        project.zone = project_data.zone
    
    project.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(project)
    
    logger.info(f"Project updated: {project.name}")
    
    return ProjectResponse(
        id=str(project.id),
        name=project.name,
        description=project.description,
        organization_id=str(project.organization_id) if project.organization_id else None,
        business_unit=project.business_unit,
        zone=project.zone,
        created_at=project.created_at,
        updated_at=project.updated_at
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a project.
    
    WARNING: This will also delete all runs, API keys, and emissions data.
    """
    try:
        proj_uuid = uuid.UUID(project_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid project ID format"
        )
    
    project = db.query(Project).filter(Project.id == proj_uuid).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    project_name = project.name
    db.delete(project)
    db.commit()
    
    logger.info(f"Project deleted: {project_name}")
    
    return None


# ============================================
# API TOKEN ENDPOINTS
# ============================================

def generate_api_key(prefix: str = "sk_live") -> tuple:
    """Generate a secure API key with hash and prefix."""
    random_part = secrets.token_urlsafe(32)
    full_key = f"{prefix}_{random_part}"
    key_hash = hashlib.sha256(full_key.encode()).hexdigest()
    key_prefix = full_key[:15]
    return full_key, key_hash, key_prefix


class TokenCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    expires_in_days: Optional[int] = 90


class TokenResponse(BaseModel):
    id: str
    name: str
    key_prefix: str
    is_active: bool
    created_at: datetime
    last_used_at: Optional[datetime] = None


class TokenWithSecret(TokenResponse):
    token: str
    warning: str = "Save this token now. You won't be able to see it again!"


@router.post("/{project_id}/tokens", response_model=TokenWithSecret, status_code=status.HTTP_201_CREATED)
async def create_token(
    project_id: str,
    token_data: TokenCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new API token for a project.
    
    **Important**: The full token is only shown once during creation.
    Store it securely - you won't be able to retrieve it again.
    
    Use this token in the X-API-Key header for AI run tracking.
    """
    try:
        proj_uuid = uuid.UUID(project_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid project ID format"
        )
    
    project = db.query(Project).filter(Project.id == proj_uuid).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Generate secure API key
    full_key, key_hash, key_prefix = generate_api_key()
    
    # Create API key record
    api_key = APIKey(
        id=uuid.uuid4(),
        project_id=proj_uuid,
        key_hash=key_hash,
        key_prefix=key_prefix,
        name=token_data.name,
        is_active=True,
        created_at=datetime.utcnow()
    )
    
    db.add(api_key)
    db.commit()
    db.refresh(api_key)
    
    logger.info(f"Created API token '{token_data.name}' for project {project_id}")
    
    return TokenWithSecret(
        id=str(api_key.id),
        name=api_key.name,
        key_prefix=api_key.key_prefix,
        is_active=api_key.is_active,
        created_at=api_key.created_at,
        last_used_at=api_key.last_used_at,
        token=full_key
    )


@router.get("/{project_id}/tokens", response_model=List[TokenResponse])
async def list_tokens(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all API tokens for a project.
    
    Full tokens are never returned for security - only prefixes.
    """
    try:
        proj_uuid = uuid.UUID(project_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid project ID format"
        )
    
    project = db.query(Project).filter(Project.id == proj_uuid).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    tokens = db.query(APIKey).filter(
        APIKey.project_id == proj_uuid,
        APIKey.is_active == True
    ).order_by(APIKey.created_at.desc()).all()
    
    return [
        TokenResponse(
            id=str(token.id),
            name=token.name,
            key_prefix=token.key_prefix,
            is_active=token.is_active,
            created_at=token.created_at,
            last_used_at=token.last_used_at
        )
        for token in tokens
    ]


@router.delete("/{project_id}/tokens/{token_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_token(
    project_id: str,
    token_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Revoke/delete an API token.
    
    The token will immediately stop working.
    """
    try:
        proj_uuid = uuid.UUID(project_id)
        token_uuid = uuid.UUID(token_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid ID format"
        )
    
    api_key = db.query(APIKey).filter(
        APIKey.id == token_uuid,
        APIKey.project_id == proj_uuid
    ).first()
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Token not found"
        )
    
    db.delete(api_key)
    db.commit()
    
    logger.info(f"Revoked API token {token_id}")
    
    return None

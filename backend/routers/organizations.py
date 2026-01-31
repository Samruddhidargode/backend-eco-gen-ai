"""
Organizations API endpoints.

POST /v1/organizations - Create organization
GET /v1/organizations - List all organizations
GET /v1/organizations/{id} - Get organization by ID
PUT /v1/organizations/{id} - Update organization
DELETE /v1/organizations/{id} - Delete organization
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid
import logging

from backend.database import get_db
from backend.models.sql_models import Organization, Project
from backend.auth_utils import get_current_user
from backend.models.extended_models import User

router = APIRouter(prefix="/v1/organizations", tags=["organizations"])
logger = logging.getLogger(__name__)


# Pydantic schemas
class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    description: Optional[str] = None
    industry: Optional[str] = None
    region: Optional[str] = None


class OrganizationUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = None
    industry: Optional[str] = None
    region: Optional[str] = None


class OrganizationResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    industry: Optional[str] = None
    region: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class OrganizationWithStats(OrganizationResponse):
    project_count: int = 0
    user_count: int = 0


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
async def create_organization(
    org_data: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new organization.
    
    Organizations are the top-level container for projects.
    Users can belong to an organization and access its projects.
    """
    # Check if organization with same name already exists
    existing = db.query(Organization).filter(Organization.name == org_data.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Organization with this name already exists"
        )
    
    # Create organization
    organization = Organization(
        id=uuid.uuid4(),
        name=org_data.name,
        region=org_data.region,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    db.add(organization)
    
    # Optionally associate user with organization
    if not current_user.organization_id:
        current_user.organization_id = organization.id
    
    db.commit()
    db.refresh(organization)
    
    logger.info(f"Organization created: {organization.name} by user {current_user.email}")
    
    return OrganizationResponse(
        id=str(organization.id),
        name=organization.name,
        description=org_data.description,
        industry=org_data.industry,
        region=organization.region,
        created_at=organization.created_at,
        updated_at=organization.updated_at
    )


@router.get("", response_model=List[OrganizationWithStats])
async def list_organizations(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all organizations.
    
    Returns organizations with project and user counts.
    """
    organizations = db.query(Organization).offset(skip).limit(limit).all()
    
    result = []
    for org in organizations:
        project_count = db.query(Project).filter(Project.organization_id == org.id).count()
        user_count = db.query(User).filter(User.organization_id == org.id).count()
        
        result.append(OrganizationWithStats(
            id=str(org.id),
            name=org.name,
            description=None,
            industry=None,
            region=org.region,
            created_at=org.created_at,
            updated_at=org.updated_at,
            project_count=project_count,
            user_count=user_count
        ))
    
    return result


@router.get("/{organization_id}", response_model=OrganizationWithStats)
async def get_organization(
    organization_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get organization by ID.
    
    Returns organization details with project and user counts.
    """
    try:
        org_uuid = uuid.UUID(organization_id)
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
    
    project_count = db.query(Project).filter(Project.organization_id == organization.id).count()
    user_count = db.query(User).filter(User.organization_id == organization.id).count()
    
    return OrganizationWithStats(
        id=str(organization.id),
        name=organization.name,
        description=None,
        industry=None,
        region=organization.region,
        created_at=organization.created_at,
        updated_at=organization.updated_at,
        project_count=project_count,
        user_count=user_count
    )


@router.put("/{organization_id}", response_model=OrganizationResponse)
async def update_organization(
    organization_id: str,
    org_data: OrganizationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update organization details.
    
    Only provided fields will be updated.
    """
    try:
        org_uuid = uuid.UUID(organization_id)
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
    
    # Update fields if provided
    if org_data.name is not None:
        # Check for duplicate name
        existing = db.query(Organization).filter(
            Organization.name == org_data.name,
            Organization.id != org_uuid
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Organization with this name already exists"
            )
        organization.name = org_data.name
    
    if org_data.region is not None:
        organization.region = org_data.region
    
    organization.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(organization)
    
    logger.info(f"Organization updated: {organization.name}")
    
    return OrganizationResponse(
        id=str(organization.id),
        name=organization.name,
        description=org_data.description,
        industry=org_data.industry,
        region=organization.region,
        created_at=organization.created_at,
        updated_at=organization.updated_at
    )


@router.delete("/{organization_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_organization(
    organization_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete an organization.
    
    WARNING: This will also delete all projects under the organization.
    """
    try:
        org_uuid = uuid.UUID(organization_id)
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
    
    # Remove organization_id from users
    db.query(User).filter(User.organization_id == org_uuid).update(
        {"organization_id": None}
    )
    
    org_name = organization.name
    db.delete(organization)
    db.commit()
    
    logger.info(f"Organization deleted: {org_name}")
    
    return None

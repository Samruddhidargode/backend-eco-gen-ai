"""
API Key Management endpoints.

POST /v1/projects/{project_id}/keys - Create new API key
GET /v1/projects/{project_id}/keys - List all API keys
GET /v1/keys/{key_id} - Get API key details
PATCH /v1/keys/{key_id} - Update API key (rename, activate/deactivate)
DELETE /v1/keys/{key_id} - Revoke/delete API key
POST /v1/keys/{key_id}/rotate - Rotate API key (generate new key)
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
import secrets
import hashlib
import logging

from backend.database import get_db
from backend.models.sql_models import Project, APIKey
from backend.auth import verify_api_key

router = APIRouter(prefix="/v1", tags=["api-keys"])
logger = logging.getLogger(__name__)


# Pydantic schemas
class APIKeyCreate(BaseModel):
    name: str = Field(..., description="Friendly name for the API key", max_length=255)
    description: Optional[str] = Field(None, description="Optional description")


class APIKeyUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    is_active: Optional[bool] = Field(None, description="Activate or deactivate the key")


class APIKeyResponse(BaseModel):
    id: str
    project_id: str
    name: str
    key_prefix: str
    is_active: bool
    created_at: str
    last_used_at: Optional[str]
    # Never return full key or hash for security


class APIKeyWithSecret(APIKeyResponse):
    """Only returned when creating/rotating - includes full key once"""
    key: str
    warning: str = "Save this key now. You won't be able to see it again!"


def generate_api_key(prefix: str = "sk_live") -> tuple[str, str, str]:
    """
    Generate a secure API key.
    
    Returns:
        (full_key, hash, prefix_to_store)
    """
    random_part = secrets.token_urlsafe(32)  # 32 bytes = 256 bits
    full_key = f"{prefix}_{random_part}"
    key_hash = hashlib.sha256(full_key.encode()).hexdigest()
    key_prefix = full_key[:15]  # Store first 15 chars for display
    
    return full_key, key_hash, key_prefix


@router.post("/projects/{project_id}/keys", status_code=status.HTTP_201_CREATED, response_model=APIKeyWithSecret)
async def create_api_key(
    project_id: UUID,
    key_data: APIKeyCreate,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Create a new API key for a project.
    
    **Important**: The full API key is only shown once during creation.
    Store it securely - you won't be able to retrieve it again.
    
    Example:
    ```json
    {
        "name": "Production Server",
        "description": "Main production API key"
    }
    ```
    
    Returns the full key that should be used for authentication.
    """
    # Verify user has access to this project
    if str(project_id) != str(project.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to create API keys for this project"
        )
    
    # Generate secure API key
    full_key, key_hash, key_prefix = generate_api_key()
    
    # Create API key record
    api_key = APIKey(
        project_id=project_id,
        key_hash=key_hash,
        key_prefix=key_prefix,
        name=key_data.name,
        is_active=True
    )
    
    db.add(api_key)
    db.commit()
    db.refresh(api_key)
    
    logger.info(f"Created API key '{key_data.name}' for project {project_id}")
    
    return {
        "id": str(api_key.id),
        "project_id": str(api_key.project_id),
        "name": api_key.name,
        "key_prefix": api_key.key_prefix,
        "is_active": api_key.is_active,
        "created_at": api_key.created_at.isoformat(),
        "last_used_at": api_key.last_used_at.isoformat() if api_key.last_used_at else None,
        "key": full_key,  # Only time the full key is returned
        "warning": "Save this key now. You won't be able to see it again!"
    }


@router.get("/projects/{project_id}/keys", response_model=List[APIKeyResponse])
async def list_api_keys(
    project_id: UUID,
    include_inactive: bool = False,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    List all API keys for a project.
    
    Query Parameters:
    - include_inactive: Include deactivated keys (default: false)
    
    **Note**: Full API keys are never returned for security.
    Only the key prefix is shown (e.g., "sk_live_abc...").
    """
    if str(project_id) != str(project.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view API keys for this project"
        )
    
    query = db.query(APIKey).filter(APIKey.project_id == project_id)
    
    if not include_inactive:
        query = query.filter(APIKey.is_active == True)
    
    keys = query.order_by(APIKey.created_at.desc()).all()
    
    return [
        {
            "id": str(key.id),
            "project_id": str(key.project_id),
            "name": key.name,
            "key_prefix": key.key_prefix,
            "is_active": key.is_active,
            "created_at": key.created_at.isoformat(),
            "last_used_at": key.last_used_at.isoformat() if key.last_used_at else None
        }
        for key in keys
    ]


@router.get("/keys/{key_id}", response_model=APIKeyResponse)
async def get_api_key(
    key_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Get details of a specific API key.
    
    Shows usage statistics and metadata, but never the full key.
    """
    api_key = db.query(APIKey).filter(
        APIKey.id == key_id,
        APIKey.project_id == project.id
    ).first()
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found or doesn't belong to your project"
        )
    
    return {
        "id": str(api_key.id),
        "project_id": str(api_key.project_id),
        "name": api_key.name,
        "key_prefix": api_key.key_prefix,
        "is_active": api_key.is_active,
        "created_at": api_key.created_at.isoformat(),
        "last_used_at": api_key.last_used_at.isoformat() if api_key.last_used_at else None
    }


@router.patch("/keys/{key_id}", response_model=APIKeyResponse)
async def update_api_key(
    key_id: UUID,
    update_data: APIKeyUpdate,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Update API key details.
    
    Can update:
    - name: Rename the key
    - is_active: Activate or deactivate the key
    
    Example: Deactivate a compromised key
    ```json
    {
        "is_active": false
    }
    ```
    """
    api_key = db.query(APIKey).filter(
        APIKey.id == key_id,
        APIKey.project_id == project.id
    ).first()
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    
    # Update fields
    if update_data.name is not None:
        api_key.name = update_data.name
    
    if update_data.is_active is not None:
        api_key.is_active = update_data.is_active
        if not update_data.is_active:
            logger.warning(f"API key {key_id} deactivated")
    
    db.commit()
    db.refresh(api_key)
    
    return {
        "id": str(api_key.id),
        "project_id": str(api_key.project_id),
        "name": api_key.name,
        "key_prefix": api_key.key_prefix,
        "is_active": api_key.is_active,
        "created_at": api_key.created_at.isoformat(),
        "last_used_at": api_key.last_used_at.isoformat() if api_key.last_used_at else None
    }


@router.delete("/keys/{key_id}")
async def delete_api_key(
    key_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Permanently delete an API key.
    
    ⚠️ **Warning**: This action cannot be undone.
    All requests using this key will immediately fail.
    
    Consider deactivating instead of deleting if you might need to audit usage later.
    """
    api_key = db.query(APIKey).filter(
        APIKey.id == key_id,
        APIKey.project_id == project.id
    ).first()
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    
    key_name = api_key.name
    db.delete(api_key)
    db.commit()
    
    logger.warning(f"API key '{key_name}' (ID: {key_id}) permanently deleted")
    
    return {
        "message": "API key deleted successfully",
        "id": str(key_id),
        "name": key_name
    }


@router.post("/keys/{key_id}/rotate", status_code=status.HTTP_201_CREATED, response_model=APIKeyWithSecret)
async def rotate_api_key(
    key_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Rotate an API key (generate a new key, deactivate the old one).
    
    Use this when:
    - A key may have been compromised
    - Implementing key rotation policy
    - Migrating to a new key
    
    The old key is deactivated but not deleted for audit purposes.
    The new key has the same name with " (Rotated)" appended.
    
    **Important**: Store the new key immediately - it's only shown once!
    """
    old_key = db.query(APIKey).filter(
        APIKey.id == key_id,
        APIKey.project_id == project.id
    ).first()
    
    if not old_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    
    # Deactivate old key
    old_key.is_active = False
    
    # Generate new key
    full_key, key_hash, key_prefix = generate_api_key()
    
    new_key = APIKey(
        project_id=project.id,
        key_hash=key_hash,
        key_prefix=key_prefix,
        name=f"{old_key.name} (Rotated)",
        is_active=True
    )
    
    db.add(new_key)
    db.commit()
    db.refresh(new_key)
    
    logger.info(f"Rotated API key {key_id} → {new_key.id}")
    
    return {
        "id": str(new_key.id),
        "project_id": str(new_key.project_id),
        "name": new_key.name,
        "key_prefix": new_key.key_prefix,
        "is_active": new_key.is_active,
        "created_at": new_key.created_at.isoformat(),
        "last_used_at": None,
        "key": full_key,
        "warning": "Save this key now. You won't be able to see it again!"
    }


@router.get("/keys/{key_id}/usage")
async def get_api_key_usage(
    key_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Get usage statistics for an API key.
    
    Shows:
    - Total runs made with this key
    - Last used timestamp
    - Total emissions tracked
    """
    from backend.models.sql_models import Run, Emission
    from sqlalchemy import func, and_
    
    api_key = db.query(APIKey).filter(
        APIKey.id == key_id,
        APIKey.project_id == project.id
    ).first()
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    
    # Get usage statistics
    # Note: We don't directly track which key was used for each run
    # This shows project-wide stats for context
    total_runs = db.query(func.count(Run.id)).filter(
        Run.project_id == project.id
    ).scalar()
    
    total_emissions = db.query(func.sum(Emission.emissions_total_g)).join(
        Run, Run.id == Emission.run_id
    ).filter(
        Run.project_id == project.id
    ).scalar() or 0
    
    return {
        "key_id": str(key_id),
        "key_name": api_key.name,
        "key_prefix": api_key.key_prefix,
        "is_active": api_key.is_active,
        "created_at": api_key.created_at.isoformat(),
        "last_used_at": api_key.last_used_at.isoformat() if api_key.last_used_at else None,
        "project_stats": {
            "total_runs": total_runs,
            "total_emissions_grams": float(total_emissions),
            "note": "Project-wide statistics (run-level key tracking not implemented)"
        }
    }

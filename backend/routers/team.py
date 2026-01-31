"""
Team Collaboration API endpoints.

POST /v1/projects/{project_id}/members - Invite team member
GET /v1/projects/{project_id}/members - List team members
PATCH /v1/projects/{project_id}/members/{user_id} - Update member role
DELETE /v1/projects/{project_id}/members/{user_id} - Remove member
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field
import logging

from backend.database import get_db
from backend.models.sql_models import Project
from backend.models.extended_models import ProjectMember, User
from backend.auth import verify_api_key

router = APIRouter(prefix="/v1", tags=["team"])
logger = logging.getLogger(__name__)


# Pydantic schemas
class MemberInvite(BaseModel):
    email: EmailStr
    role: str = Field(..., description="owner, admin, developer, viewer")
    can_create_runs: bool = True
    can_manage_limits: bool = False
    can_view_api_keys: bool = False
    can_invite_members: bool = False


class MemberUpdate(BaseModel):
    role: Optional[str] = None
    can_create_runs: Optional[bool] = None
    can_manage_limits: Optional[bool] = None
    can_view_api_keys: Optional[bool] = None
    can_invite_members: Optional[bool] = None


@router.get("/projects/{project_id}/members")
async def list_project_members(
    project_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    List all team members with access to this project.
    
    Shows:
    - User details (name, email)
    - Role (owner, admin, developer, viewer)
    - Permissions (create_runs, view_emissions, manage_limits, view_api_keys)
    - Activity (last_activity timestamp)
    """
    if str(project_id) != str(project.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view members of this project"
        )
    
    members = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id
    ).all()
    
    result = []
    for member in members:
        user = db.query(User).filter(User.id == member.user_id).first()
        
        result.append({
            "id": str(member.id),
            "user_id": str(member.user_id),
            "email": user.email if user else "unknown",
            "full_name": user.full_name if user else None,
            "role": member.role,
            "permissions": {
                "can_create_runs": member.can_create_runs,
                "can_view_emissions": member.can_view_emissions,
                "can_manage_limits": member.can_manage_limits,
                "can_view_api_keys": member.can_view_api_keys
            },
            "invited_at": member.invited_at.isoformat(),
            "last_activity": member.last_activity.isoformat() if member.last_activity else None
        })
    
    return {
        "project_id": str(project_id),
        "count": len(result),
        "members": result
    }


@router.post("/projects/{project_id}/members", status_code=status.HTTP_201_CREATED)
async def invite_member(
    project_id: UUID,
    invite_data: MemberInvite,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Invite a team member to the project.
    
    Roles:
    - **owner**: Full control (can delete project, invite/remove members)
    - **admin**: Manage settings, limits, API keys
    - **developer**: Create runs, view emissions
    - **viewer**: Read-only access to emissions data
    
    Example:
    ```json
    {
        "email": "alice@company.com",
        "role": "developer",
        "can_create_runs": true,
        "can_view_emissions": true,
        "can_manage_limits": false
    }
    ```
    """
    if str(project_id) != str(project.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to invite members to this project"
        )
    
    # Check if user exists
    user = db.query(User).filter(User.email == invite_data.email).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No user found with email {invite_data.email}. User must sign up first."
        )
    
    # Check if already a member
    existing = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == user.id
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a member of this project"
        )
    
    # Create membership
    member = ProjectMember(
        project_id=project_id,
        user_id=user.id,
        role=invite_data.role,
        can_create_runs=invite_data.can_create_runs,
        can_manage_limits=invite_data.can_manage_limits,
        can_view_api_keys=invite_data.can_view_api_keys,
        can_invite_members=invite_data.can_invite_members,
        invited_at=datetime.utcnow()
    )
    
    db.add(member)
    db.commit()
    db.refresh(member)
    
    logger.info(f"User {user.email} invited to project {project_id} as {invite_data.role}")
    
    return {
        "id": str(member.id),
        "user_id": str(user.id),
        "email": user.email,
        "role": member.role,
        "permissions": {
            "can_create_runs": member.can_create_runs,
            "can_manage_limits": member.can_manage_limits,
            "can_view_api_keys": member.can_view_api_keys,
            "can_invite_members": member.can_invite_members
        },
        "invited_at": member.invited_at.isoformat()
    }


@router.patch("/projects/{project_id}/members/{user_id}")
async def update_member(
    project_id: UUID,
    user_id: UUID,
    update_data: MemberUpdate,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Update team member role or permissions.
    
    Example: Promote developer to admin
    ```json
    {
        "role": "admin",
        "can_manage_limits": true,
        "can_view_api_keys": true
    }
    ```
    """
    if str(project_id) != str(project.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to manage members of this project"
        )
    
    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == user_id
    ).first()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found"
        )
    
    # Update fields
    if update_data.role is not None:
        member.role = update_data.role
    if update_data.can_create_runs is not None:
        member.can_create_runs = update_data.can_create_runs
    if update_data.can_view_emissions is not None:
        member.can_view_emissions = update_data.can_view_emissions
    if update_data.can_manage_limits is not None:
        member.can_manage_limits = update_data.can_manage_limits
    if update_data.can_view_api_keys is not None:
        member.can_view_api_keys = update_data.can_view_api_keys
    
    db.commit()
    db.refresh(member)
    
    user = db.query(User).filter(User.id == user_id).first()
    
    return {
        "id": str(member.id),
        "user_id": str(user_id),
        "email": user.email if user else None,
        "role": member.role,
        "permissions": {
            "can_create_runs": member.can_create_runs,
            "can_view_emissions": member.can_view_emissions,
            "can_manage_limits": member.can_manage_limits,
            "can_view_api_keys": member.can_view_api_keys
        }
    }


@router.delete("/projects/{project_id}/members/{user_id}")
async def remove_member(
    project_id: UUID,
    user_id: UUID,
    project: Project = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    """
    Remove a team member from the project.
    
    The member will lose all access to this project's data.
    """
    if str(project_id) != str(project.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to manage members of this project"
        )
    
    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == user_id
    ).first()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found"
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    
    db.delete(member)
    db.commit()
    
    logger.info(f"User {user.email if user else user_id} removed from project {project_id}")
    
    return {
        "message": "Member removed from project",
        "user_id": str(user_id),
        "email": user.email if user else None
    }

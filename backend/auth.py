"""
API key authentication.

Responsibilities:
- Validate API key from X-API-Key header or Authorization header
- Resolve project_id associated with key
- Reject unauthorized requests
"""
from fastapi import Depends, HTTPException, status, Request, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, APIKeyHeader
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
import hashlib
import secrets

from backend.database import get_db
from backend.models.sql_models import APIKey, Project

security = HTTPBearer(auto_error=False)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def hash_api_key(key: str) -> str:
    """Hash an API key for storage."""
    return hashlib.sha256(key.encode()).hexdigest()


def generate_api_key() -> tuple[str, str, str]:
    """
    Generate a new API key.
    
    Returns:
        Tuple of (plaintext_key, key_hash, key_prefix)
        - plaintext_key: The actual key (only shown once)
        - key_hash: Hashed version for storage
        - key_prefix: Display prefix (e.g., "sk_live_abc")
    """
    # Generate random key
    random_part = secrets.token_urlsafe(32)
    plaintext_key = f"sk_live_{random_part}"
    
    # Create hash
    key_hash = hash_api_key(plaintext_key)
    
    # Create prefix for display
    key_prefix = f"sk_live_{random_part[:8]}"
    
    return plaintext_key, key_hash, key_prefix


async def verify_api_key(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    x_api_key: Optional[str] = Depends(api_key_header),
    db: Session = Depends(get_db)
) -> Project:
    """
    Verify API key and return associated project.
    
    Supports two authentication methods:
    1. X-API-Key header: X-API-Key: sk_live_xxx
    2. Authorization header: Authorization: Bearer sk_live_xxx
    
    Usage in routes:
        @app.get("/protected")
        async def protected_route(project: Project = Depends(verify_api_key)):
            return {"project_id": project.id}
    
    Args:
        credentials: HTTP Bearer token from Authorization header
        x_api_key: API key from X-API-Key header
        db: Database session
        
    Returns:
        Project associated with the API key
        
    Raises:
        HTTPException: If key is invalid or inactive
    """
    # Get key from X-API-Key header or Authorization Bearer
    key = None
    if x_api_key:
        key = x_api_key
    elif credentials:
        key = credentials.credentials
    
    if not key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    key_hash = hash_api_key(key)
    
    # Look up API key
    api_key = db.query(APIKey).filter(
        APIKey.key_hash == key_hash,
        APIKey.is_active == True
    ).first()
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or inactive API key",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    # Update last used timestamp
    api_key.last_used_at = datetime.now()
    db.commit()
    
    # Get associated project
    project = db.query(Project).filter(Project.id == api_key.project_id).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Project not found for API key"
        )
    
    return project


async def optional_verify_api_key(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: Session = Depends(get_db)
) -> Optional[Project]:
    """
    Optional authentication - returns None if no credentials provided.
    
    Useful for endpoints that can work with or without authentication.
    """
    if not credentials:
        return None
    
    return await verify_api_key(credentials, db)

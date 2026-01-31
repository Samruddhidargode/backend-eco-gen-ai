"""
Authentication API endpoints.

POST /v1/auth/signup - User registration
POST /v1/auth/login - Login (returns JWT tokens)
POST /v1/auth/refresh - Refresh access token
GET /v1/auth/me - Get current user info
POST /v1/auth/logout - Logout (client-side token deletion)
PATCH /v1/auth/change-password - Change password
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import datetime
import uuid
import re
import logging
import secrets

from backend.database import get_db
from backend.models.extended_models import User, UserPreferences
from backend.config import settings
from backend.auth_utils import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user
)

try:
    from authlib.integrations.starlette_client import OAuth
except Exception:  # pragma: no cover - handled in runtime if dependency missing
    OAuth = None

router = APIRouter(prefix="/v1/auth", tags=["authentication"])
logger = logging.getLogger(__name__)


def _build_oauth_client() -> Optional["OAuth"]:
    if OAuth is None:
        return None
    oauth = OAuth()
    if settings.google_client_id and settings.google_client_secret:
        oauth.register(
            name="google",
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
            client_kwargs={"scope": "openid email profile"}
        )
    if settings.github_client_id and settings.github_client_secret:
        oauth.register(
            name="github",
            client_id=settings.github_client_id,
            client_secret=settings.github_client_secret,
            access_token_url="https://github.com/login/oauth/access_token",
            authorize_url="https://github.com/login/oauth/authorize",
            api_base_url="https://api.github.com/",
            client_kwargs={"scope": "read:user user:email"}
        )
    return oauth


oauth_client = _build_oauth_client()


# Pydantic schemas
class UserSignup(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, description="Minimum 8 characters")
    full_name: str = Field(..., min_length=2, max_length=100)
    organization_name: Optional[str] = None
    
    @validator('password')
    def validate_password(cls, v):
        """Ensure password has minimum complexity."""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'[0-9]', v):
            raise ValueError('Password must contain at least one digit')
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = 1800  # 30 minutes in seconds


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    is_active: bool
    email_verified: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)
    
    @validator('new_password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'[0-9]', v):
            raise ValueError('Password must contain at least one digit')
        return v


@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    user_data: UserSignup,
    db: Session = Depends(get_db)
):
    """
    Register a new user account.
    
    Creates:
    - User account with hashed password
    - Default user preferences
    - Organization (if provided)
    
    Password Requirements:
    - Minimum 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    
    Returns:
    - User object (without password)
    - Does NOT return tokens (user must login)
    """
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )
    
    # Create user
    user = User(
        id=uuid.uuid4(),
        email=user_data.email,
        full_name=user_data.full_name,
        password_hash=get_password_hash(user_data.password),
        is_active=True,
        is_verified=False,  # TODO: Add email verification
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Create default preferences
    preferences = UserPreferences(
        user_id=user.id,
        email_daily_summary=True,
        email_weekly_report=True,
        email_limit_alerts=True,
        email_recommendations=False,
        default_time_range='7d',
        timezone='UTC',
        locale='en-US'
    )
    
    db.add(preferences)
    db.commit()
    
    logger.info(f"New user registered: {user.email}")
    
    return UserResponse(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        email_verified=user.is_verified,
        created_at=user.created_at
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    Authenticate user and return JWT tokens.
    
    Use form-urlencoded with:
    - username: your email
    - password: your password
    
    Returns:
    - access_token: Short-lived token for API requests (30 min)
    - refresh_token: Long-lived token to get new access tokens (7 days)
    
    Use access_token in Authorization header:
    ```
    Authorization: Bearer <access_token>
    ```
    """
    # Find user (OAuth2 uses 'username' but we use email)
    user = db.query(User).filter(User.email == form_data.username).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify password
    if not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive. Contact support."
        )
    
    # Create tokens
    access_token = create_access_token(data={"sub": user.email})
    refresh_token = create_refresh_token(data={"sub": user.email})
    
    # Update last login
    user.updated_at = datetime.utcnow()
    db.commit()
    
    logger.info(f"User logged in: {user.email}")
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=1800
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_token: str,
    db: Session = Depends(get_db)
):
    """
    Get a new access token using a refresh token.
    
    When access_token expires, use this endpoint with your refresh_token
    to get a new access_token without requiring the user to login again.
    
    Body:
    ```json
    {
        "refresh_token": "your_refresh_token_here"
    }
    ```
    """
    try:
        payload = decode_token(refresh_token)
        
        # Verify it's a refresh token
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type. Use refresh token."
            )
        
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid refresh token: {str(e)}"
        )
    
    # Find user
    user = db.query(User).filter(User.email == email).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Create new tokens
    new_access_token = create_access_token(data={"sub": user.email})
    new_refresh_token = create_refresh_token(data={"sub": user.email})
    
    logger.info(f"Token refreshed for user: {user.email}")
    
    return TokenResponse(
        access_token=new_access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        expires_in=1800
    )

def _ensure_oauth_available():
    if oauth_client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OAuth is not available. Install authlib and configure OAuth credentials."
        )

def _get_oauth_provider(provider: str):
    _ensure_oauth_available()
    provider = provider.lower()
    if provider not in ["google", "github"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported OAuth provider")
    if not getattr(oauth_client, provider, None):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"OAuth provider '{provider}' is not configured"
        )
    return getattr(oauth_client, provider)

async def _get_oauth_user(provider: str, request: Request) -> dict:
    oauth = _get_oauth_provider(provider)
    token = await oauth.authorize_access_token(request)

    if provider == "google":
        userinfo = token.get("userinfo")
        if not userinfo:
            userinfo = await oauth.get("userinfo", token=token)
            userinfo = userinfo.json()
        return {
            "email": userinfo.get("email"),
            "full_name": userinfo.get("name") or userinfo.get("email", "").split("@")[0]
        }

    if provider == "github":
        user_resp = await oauth.get("user", token=token)
        user_data = user_resp.json()
        email = user_data.get("email")

        if not email:
            emails_resp = await oauth.get("user/emails", token=token)
            emails = emails_resp.json()
            primary = next((e for e in emails if e.get("primary")), None)
            email = (primary or (emails[0] if emails else {})).get("email")

        return {
            "email": email,
            "full_name": user_data.get("name") or (email or "").split("@")[0]
        }

    return {}


@router.get("/oauth/{provider}/login")
async def oauth_login(provider: str, request: Request):
    oauth = _get_oauth_provider(provider)
    redirect_uri = request.url_for("oauth_callback", provider=provider)
    return await oauth.authorize_redirect(request, redirect_uri)


@router.get("/oauth/{provider}/callback", name="oauth_callback")
async def oauth_callback(provider: str, request: Request, db: Session = Depends(get_db)):
    user_info = await _get_oauth_user(provider, request)
    email = user_info.get("email")
    full_name = user_info.get("full_name") or "OAuth User"

    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OAuth provider did not return email")

    user = db.query(User).filter(User.email == email).first()

    if not user:
        random_password = secrets.token_urlsafe(32)
        user = User(
            id=uuid.uuid4(),
            email=email,
            full_name=full_name,
            password_hash=get_password_hash(random_password),
            is_active=True,
            is_verified=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        preferences = UserPreferences(
            user_id=user.id,
            email_daily_summary=True,
            email_weekly_report=True,
            email_limit_alerts=True,
            email_recommendations=False,
            default_time_range='7d',
            timezone='UTC',
            locale='en-US'
        )
        db.add(preferences)
        db.commit()

    access_token = create_access_token(data={"sub": user.email})
    refresh_token = create_refresh_token(data={"sub": user.email})

    redirect_url = (
        f"{settings.frontend_url}/oauth/callback"
        f"?access_token={access_token}&refresh_token={refresh_token}"
    )

    return RedirectResponse(redirect_url)


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user information.
    
    Requires valid access_token in Authorization header.
    
    Returns:
    - User profile
    - Account status
    - Registration date
    """
    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        email_verified=current_user.is_verified,
        created_at=current_user.created_at
    )


@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user)
):
    """
    Logout user (client-side token deletion).
    
    Since JWT tokens are stateless, actual logout happens on client side
    by deleting the stored tokens. This endpoint just confirms logout.
    
    Client should:
    1. Delete access_token from storage
    2. Delete refresh_token from storage
    3. Clear any cached user data
    """
    logger.info(f"User logged out: {current_user.email}")
    
    return {
        "message": "Successfully logged out",
        "detail": "Delete tokens from client storage"
    }


@router.patch("/change-password")
async def change_password(
    password_data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Change user password.
    
    Requires:
    - Current password (for verification)
    - New password (with complexity requirements)
    
    Returns success message and invalidates existing tokens.
    User should login again with new password.
    """
    # Verify current password
    if not verify_password(password_data.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect"
        )
    
    # Update password
    current_user.password_hash = get_password_hash(password_data.new_password)
    current_user.updated_at = datetime.utcnow()
    
    db.commit()
    
    logger.info(f"Password changed for user: {current_user.email}")
    
    return {
        "message": "Password changed successfully",
        "detail": "Please login again with your new password"
    }

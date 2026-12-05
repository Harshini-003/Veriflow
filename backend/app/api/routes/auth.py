"""Authentication routes: Sign Up, Log In, One-Click Demo Login, and Profile."""

from __future__ import annotations

from uuid import uuid4
from secrets import token_urlsafe
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.schemas import (
    AuthResponse,
    DemoLoginRequest,
    LoginRequest,
    SignupRequest,
    UserResponse,
)
from app.core.config import get_settings
from app.core.security import (
    DEMO_ACCOUNT_DOMAIN,
    LEGACY_DEMO_EMAILS,
    create_access_token,
    generate_api_key,
    get_current_user,
    hash_password,
    verify_password,
)
from app.db.connection import get_db
from app.db.models import User
from app.db.repository import create_user, get_user_by_email


router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        created_at=user.created_at,
    )


def _issue_auth_response(user: User) -> AuthResponse:
    token = create_access_token(subject=user.email, role=user.role, user_id=user.id)
    return AuthResponse(access_token=token, user=_to_user_response(user))


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, db: Session = Depends(get_db)) -> AuthResponse:
    """Register a Risk Analyst account."""
    if payload.email.lower() in LEGACY_DEMO_EMAILS or payload.email.lower().endswith(f"@{DEMO_ACCOUNT_DOMAIN}"):
        raise HTTPException(status_code=422, detail="This address is reserved.")
    existing = get_user_by_email(db, payload.email)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this work email already exists.",
        )
    try:
        user = create_user(
            db=db,
            full_name=payload.full_name,
            email=payload.email,
            hashed_password=hash_password(payload.password),
            role="Risk Analyst",
            api_key=generate_api_key(),
        )
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with this work email already exists.") from exc
    return _issue_auth_response(user)


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    """Authenticate an existing user and return a signed JWT."""
    user = get_user_by_email(db, payload.email)
    if (user is None or not user.is_active or user.email in LEGACY_DEMO_EMAILS
        or user.email.endswith(f"@{DEMO_ACCOUNT_DOMAIN}")
        or (get_settings().app_env == "demo" and user.role == "Admin")
        or not verify_password(payload.password, user.hashed_password)):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    return _issue_auth_response(user)


@router.post("/demo-login", response_model=AuthResponse)
def demo_login(
    payload: DemoLoginRequest | None = None,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Issue a fresh, isolated Analyst demo account."""
    if not get_settings().demo_enabled:
        raise HTTPException(status_code=404, detail="Demo authentication is unavailable.")
    if payload and payload.role != "Risk Analyst":
        raise HTTPException(status_code=403, detail="Demo access is limited to Risk Analyst.")
    user = create_user(
        db=db,
        full_name="Demo Risk Analyst",
        email=f"{uuid4().hex}@{DEMO_ACCOUNT_DOMAIN}",
        hashed_password=hash_password(token_urlsafe(32)),
        role="Risk Analyst",
        api_key=generate_api_key(),
    )
    return _issue_auth_response(user)


@router.get("/capabilities")
def auth_capabilities() -> dict[str, bool]:
    return {"demo_enabled": get_settings().demo_enabled}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return the authenticated user's profile and API key."""
    return _to_user_response(current_user)

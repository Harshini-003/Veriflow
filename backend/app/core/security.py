"""JWT authentication, bcrypt password hashing, and RBAC dependencies."""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import jwt
from jwt.exceptions import InvalidTokenError
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.connection import get_db

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
LEGACY_DEMO_EMAILS = frozenset({"analyst@veriflow.ai", "admin@veriflow.ai"})
DEMO_ACCOUNT_DOMAIN = "demo.veriflow.invalid"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against its bcrypt hash."""
    return len(plain_password.encode("utf-8")) <= 72 and pwd_context.verify(plain_password, hashed_password)


def generate_api_key() -> str:
    """Generate a prefixed institutional API key."""
    return f"vf_live_{secrets.token_hex(16)}"


def create_access_token(
    subject: str,
    role: str,
    user_id: int,
    expires_delta: timedelta | None = None,
) -> str:
    """Mint a signed HS256 JWT token."""
    settings = get_settings()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.jwt_expire_minutes)
    )
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "uid": user_id,
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate an HS256 JWT token."""
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub", "uid"]},
        )
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    """Resolve authenticated User ORM object from Bearer JWT."""
    from app.db.repository import get_user_by_email

    payload = decode_access_token(token)
    email = payload.get("sub")
    if not email:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed JWT subject.")
    user = get_user_by_email(db, str(email))
    settings = get_settings()
    if (user is None or not user.is_active or user.id != payload.get("uid")
        or user.email in LEGACY_DEMO_EMAILS
        or (user.email.endswith(f"@{DEMO_ACCOUNT_DOMAIN}") and not settings.demo_enabled)
        or (settings.app_env == "demo" and user.role == "Admin")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account inactive or missing.")
    return user


def require_admin(current_user=Depends(get_current_user)):
    """Enforce Admin role for privileged MLOps actions such as model promotion."""
    if current_user.role != "Admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required to promote models or modify privileged MLOps controls.",
        )
    return current_user

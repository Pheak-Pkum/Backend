import re
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.security import (
    ACCESS,
    REFRESH,
    create_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    UserOut,
)
from app.services.progress import stats_for_user

router = APIRouter()

_USERNAME_PATTERN = re.compile(r"^[\w.-]{3,32}$")
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 6
MAX_PASSWORD_LENGTH = 128


def clean_email(value: str) -> str:
    email = value.strip().lower()
    if len(email) > 254 or not _EMAIL_PATTERN.match(email):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Enter a valid email address")
    return email


def build_user_out(db: Session, user: User) -> UserOut:
    stats = stats_for_user(db, user.id)
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        avatar_url=user.avatar_url,
        level=stats.current_level,
        xp=stats.total_xp,
        total_xp=stats.total_xp,
        games_played=stats.games_played,
        games_won=stats.games_won,
        total_score=stats.total_score,
        created_at=user.created_at.isoformat() if user.created_at else None,
        updated_at=user.updated_at.isoformat() if user.updated_at else None,
    )


def _auth_response(db: Session, user: User) -> AuthResponse:
    return AuthResponse(
        access_token=create_token(user.id, ACCESS),
        refresh_token=create_token(user.id, REFRESH),
        user=build_user_out(db, user),
    )


@lru_cache
def _dummy_hash() -> str:
    return hash_password("not-a-real-password")


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    username = payload.username.strip()
    if not _USERNAME_PATTERN.match(username):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Username must be 3-32 characters: letters, numbers, '.', '_' or '-'",
        )
    email = clean_email(payload.email)
    if not MIN_PASSWORD_LENGTH <= len(payload.password) <= MAX_PASSWORD_LENGTH:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Password must be {MIN_PASSWORD_LENGTH}-{MAX_PASSWORD_LENGTH} characters",
        )

    if db.scalar(select(User.id).where(func.lower(User.username) == username.lower())):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Username is already taken")
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Email is already registered")

    full_name = (payload.full_name or "").strip() or None
    user = User(
        username=username,
        email=email,
        password_hash=hash_password(payload.password),
        full_name=full_name[:120] if full_name else None,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _auth_response(db, user)


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    identifier = payload.username.strip().lower()
    user = db.scalar(
        select(User).where(
            or_(func.lower(User.username) == identifier, User.email == identifier)
        )
    )
    # Always run one hash so a missing account takes as long as a wrong password.
    stored_hash = user.password_hash if user else _dummy_hash()
    if not verify_password(payload.password, stored_hash) or user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid username or password")
    return _auth_response(db, user)


@router.post("/refresh", response_model=AuthResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)) -> AuthResponse:
    user_id = decode_token(payload.refresh_token, REFRESH)
    user = db.get(User, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired refresh token")
    return _auth_response(db, user)


@router.post("/logout")
def logout() -> dict[str, str]:
    # Tokens are stateless; the client discards them. Kept so the app's logout call succeeds.
    return {"status": "ok"}

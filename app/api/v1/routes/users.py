from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.routes.auth import build_user_out, clean_email
from app.db.session import get_db
from app.models import User
from app.schemas.auth import UserOut, UserUpdate
from app.schemas.game import LevelProgress, UserStats
from app.services.progress import level_progress_for_user, stats_for_user

router = APIRouter()


@router.get("/me", response_model=UserOut)
def read_me(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> UserOut:
    return build_user_out(db, user)


@router.put("/me", response_model=UserOut)
def update_me(
    payload: UserUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    if payload.email is not None:
        email = clean_email(payload.email)
        taken = db.scalar(select(User.id).where(User.email == email, User.id != user.id))
        if taken:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Email is already registered")
        user.email = email
    if payload.full_name is not None:
        full_name = payload.full_name.strip()
        user.full_name = full_name[:120] or None
    db.commit()
    db.refresh(user)
    return build_user_out(db, user)


@router.get("/stats", response_model=UserStats)
def read_stats(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> UserStats:
    return stats_for_user(db, user.id)


@router.get("/progress", response_model=list[LevelProgress])
def read_progress(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[LevelProgress]:
    """Per-level best score, stars and unlock state for the level map."""
    return level_progress_for_user(db, user.id)

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.routes.levels import LEVEL_CONFIGS
from app.db.session import get_db
from app.models.user import GameResult, GuestGameResult, User
from app.schemas.game import (
    GameResultIn,
    GameResultOut,
    GuestMergeIn,
    GuestMergeOut,
    GuestResultIn,
)
from app.services.progress import calculate_stars, calculate_xp, stats_for_user
from app.schemas.game import GuestMergeIn, GuestMergeOut
from app.services.guest_merge import merge_guest_progress
from app.schemas.game import GameResultIn, GuestResultIn

router = APIRouter()

# Highest score a legitimate game can reach: every tile pair matched for 100 points
# (the board can be doubled once by "Add Rows") plus the full time bonus of 5 per second.
_POINTS_PER_PAIR = 100
_BOARD_MULTIPLIER = 2
_TIME_BONUS_PER_SECOND = 5


@router.post("/results", response_model=GameResultOut, status_code=status.HTTP_201_CREATED)
def submit_result(
    payload: GameResultIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GameResultOut:
    config = LEVEL_CONFIGS.get(payload.level_id)
    if config is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Level {payload.level_id} not found")

    max_score = (
        config["pair_count"] * _BOARD_MULTIPLIER * _POINTS_PER_PAIR
        + config["time_limit_seconds"] * _TIME_BONUS_PER_SECOND
    )
    score = min(payload.score, max_score)
    words_matched = min(payload.words_matched, payload.total_words)

    previous_best = db.scalar(
        select(func.max(GameResult.score)).where(
            GameResult.user_id == user.id, GameResult.level_id == payload.level_id
        )
    )

    stars_earned = (
        payload.stars_earned
        if payload.is_completed and 1 <= payload.stars_earned <= 3
        else calculate_stars(words_matched, payload.total_words)
    )

    result = GameResult(
        user_id=user.id,
        level_id=payload.level_id,
        score=score,
        time_spent_seconds=min(payload.time_spent_seconds, config["time_limit_seconds"]),
        words_matched=words_matched,
        total_words=payload.total_words,
        is_completed=payload.is_completed,
        is_target_reached=score >= config["target_score"],
        stars_earned=stars_earned,
        xp_earned=calculate_xp(score, words_matched),
    )
    db.add(result)
    db.commit()
    db.refresh(result)

    unlocked = (
        payload.level_id + 1
        if payload.is_completed and payload.level_id < len(LEVEL_CONFIGS)
        else None
    )
    return GameResultOut(
        id=result.id,
        level_id=result.level_id,
        score=result.score,
        stars_earned=result.stars_earned,
        xp_earned=result.xp_earned,
        is_completed=result.is_completed,
        is_target_reached=result.is_target_reached,
        is_new_best=previous_best is None or result.score > previous_best,
        next_level_unlocked=unlocked,
        stats=stats_for_user(db, user.id),
    )


@router.post("/merge-guest", response_model=GuestMergeOut)
def post_merge_guest(
    payload: GuestMergeIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return merge_guest_progress(db, current_user, payload)


@router.post("/guest-results")
def save_guest_result(payload: GuestResultIn, db: Session = Depends(get_db)):
    config = LEVEL_CONFIGS.get(payload.level_id)
    if config is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Level {payload.level_id} not found"
        )

    max_score = (
        config["pair_count"] * _BOARD_MULTIPLIER * _POINTS_PER_PAIR
        + config["time_limit_seconds"] * _TIME_BONUS_PER_SECOND
    )
    score = min(payload.score, max_score)
    words_matched = min(payload.words_matched, payload.total_words)
    time_spent = min(payload.time_spent_seconds, config["time_limit_seconds"])
    stars_earned = (
        payload.stars_earned
        if payload.is_completed and 1 <= payload.stars_earned <= 3
        else calculate_stars(words_matched, payload.total_words)
    )
    is_target_reached = score >= config["target_score"]

    row = (
        db.query(GuestGameResult)
        .filter_by(guest_id=payload.guest_id, level_id=payload.level_id)
        .first()
    )
    if row is None:
        row = GuestGameResult(
            guest_id=payload.guest_id,
            level_id=payload.level_id,
            score=score,
            stars_earned=stars_earned,
            words_matched=words_matched,
            total_words=payload.total_words,
            time_spent_seconds=time_spent,
            is_completed=payload.is_completed,
            is_target_reached=is_target_reached,
        )
        db.add(row)
    else:
        if score > row.score:
            row.score = score
            row.time_spent_seconds = time_spent
        row.stars_earned = max(row.stars_earned, stars_earned)
        row.words_matched = max(row.words_matched, words_matched)
        row.total_words = max(row.total_words, payload.total_words)
        row.is_completed = row.is_completed or payload.is_completed
        row.is_target_reached = row.is_target_reached or is_target_reached

    db.commit()
    return {"status": "ok"}
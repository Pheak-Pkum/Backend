from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.models.merged_guest import MergedGuest
from app.models.user import GuestGameResult
from app.schemas.game import LeaderboardEntry, MyRank
from app.services.progress import ranked_totals, stats_for_users

router = APIRouter()


def _guest_ranked_totals(db: Session) -> list[tuple[str, int, int, int]]:
    """Return (guest_id, total_score, highest_level, synthetic_id) for unmerged guests."""
    merged_ids = select(MergedGuest.guest_id)

    rows = db.execute(
        select(
            GuestGameResult.guest_id,
            func.sum(GuestGameResult.score).label("total_score"),
            func.max(GuestGameResult.level_id).label("highest_level"),
            func.min(GuestGameResult.id).label("min_id"),
        )
        .where(~GuestGameResult.guest_id.in_(merged_ids))
        .group_by(GuestGameResult.guest_id)
    ).all()

    return [
        (guest_id, int(total_score or 0), int(highest_level or 1), -int(min_id))
        for guest_id, total_score, highest_level, min_id in rows
        if (total_score or 0) > 0
    ]


@router.get("", response_model=list[LeaderboardEntry])
def read_leaderboard(
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[LeaderboardEntry]:
    """Top players (signed-in users and unmerged guests) by summed best score per level."""
    user_totals = ranked_totals(db)
    guest_totals = _guest_ranked_totals(db)

    combined: list[dict] = []
    user_ids = [user_id for user_id, _ in user_totals]

    if user_ids:
        users = {
            user.id: user
            for user in db.scalars(select(User).where(User.id.in_(user_ids)))
        }
        stats = stats_for_users(db, user_ids)
        for user_id, total in user_totals:
            combined.append(
                {
                    "user_id": user_id,
                    "username": users[user_id].username,
                    "score": total,
                    "level": stats[user_id].current_level,
                    "xp": stats[user_id].total_xp,
                    "avatar_url": users[user_id].avatar_url,
                }
            )

    for guest_id, total, highest_level, synthetic_id in guest_totals:
        combined.append(
            {
                "user_id": synthetic_id,  # negative int so it never collides with real user IDs
                "username": f"Guest {guest_id[:6]}",
                "score": total,
                "level": highest_level,
                "xp": 0,
                "avatar_url": None,
            }
        )

    combined.sort(key=lambda item: item["score"], reverse=True)

    return [
        LeaderboardEntry(rank=position, **entry)
        for position, entry in enumerate(combined[:limit], start=1)
    ]


@router.get("/me", response_model=MyRank)
def read_my_rank(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> MyRank:
    """The signed-in player's position across users and unmerged guests."""
    user_totals = ranked_totals(db)
    guest_totals = _guest_ranked_totals(db)

    all_scores: list[tuple[int | None, int]] = [
        (user_id, total) for user_id, total in user_totals
    ] + [(None, total) for _, total, _, _ in guest_totals]

    all_scores.sort(key=lambda item: item[1], reverse=True)

    for position, (user_id, total) in enumerate(all_scores, start=1):
        if user_id == user.id:
            return MyRank(rank=position, score=total, total_players=len(all_scores))

    return MyRank(rank=None, score=0, total_players=len(all_scores))
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.game import LeaderboardEntry, MyRank
from app.services.progress import ranked_totals, stats_for_users

router = APIRouter()


@router.get("", response_model=list[LeaderboardEntry])
def read_leaderboard(
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[LeaderboardEntry]:
    """Top players by the sum of their best score on each level."""
    top = ranked_totals(db)[:limit]
    ids = [user_id for user_id, _ in top]
    users = {user.id: user for user in db.scalars(select(User).where(User.id.in_(ids)))}
    stats = stats_for_users(db, ids)

    return [
        LeaderboardEntry(
            rank=position,
            user_id=user_id,
            username=users[user_id].username,
            score=total,
            level=stats[user_id].current_level,
            xp=stats[user_id].total_xp,
            avatar_url=users[user_id].avatar_url,
        )
        for position, (user_id, total) in enumerate(top, start=1)
    ]


@router.get("/me", response_model=MyRank)
def read_my_rank(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> MyRank:
    """The signed-in player's position, even when they are outside the top list."""
    ranked = ranked_totals(db)
    for position, (user_id, total) in enumerate(ranked, start=1):
        if user_id == user.id:
            return MyRank(rank=position, score=total, total_players=len(ranked))
    return MyRank(rank=None, score=0, total_players=len(ranked))

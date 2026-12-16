"""Scoring rules and per-player statistics derived from stored game results."""

from collections.abc import Iterable

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.api.v1.routes.levels import LEVEL_CONFIGS
from app.models import GameResult
from app.schemas.game import LevelProgress, UserStats


def calculate_stars(words_matched: int, total_words: int) -> int:
    if words_matched <= 0 or total_words <= 0:
        return 0
    ratio = min(words_matched / total_words, 1.0)
    if ratio >= 0.9:
        return 3
    if ratio >= 0.7:
        return 2
    if ratio >= 0.5:
        return 1
    return 0


def calculate_xp(score: int, words_matched: int) -> int:
    return score // 10 + words_matched * 5


def stats_for_users(db: Session, user_ids: Iterable[int]) -> dict[int, UserStats]:
    ids = list(user_ids)
    stats = {user_id: UserStats() for user_id in ids}
    if not ids:
        return stats

    totals = db.execute(
        select(
            GameResult.user_id,
            func.count(GameResult.id),
            func.sum(case((GameResult.is_completed.is_(True), 1), else_=0)),
            func.sum(GameResult.score),
            func.max(GameResult.score),
            func.sum(GameResult.xp_earned),
        )
        .where(GameResult.user_id.in_(ids))
        .group_by(GameResult.user_id)
    ).all()
    for user_id, played, won, total_score, best_score, total_xp in totals:
        stats[user_id] = UserStats(
            games_played=played,
            games_won=int(won or 0),
            total_score=int(total_score or 0),
            best_score=int(best_score or 0),
            average_score=round((total_score or 0) / played, 1) if played else 0.0,
            total_xp=int(total_xp or 0),
        )

    completed = db.execute(
        select(GameResult.user_id, GameResult.level_id)
        .where(GameResult.user_id.in_(ids), GameResult.is_completed.is_(True))
        .distinct()
        .order_by(GameResult.level_id)
    ).all()
    for user_id, level_id in completed:
        stats[user_id].completed_levels.append(level_id)

    top_level = len(LEVEL_CONFIGS)
    for user_stats in stats.values():
        if user_stats.completed_levels:
            user_stats.current_level = min(max(user_stats.completed_levels) + 1, top_level)
    return stats


def stats_for_user(db: Session, user_id: int) -> UserStats:
    return stats_for_users(db, [user_id])[user_id]


def level_progress_for_user(db: Session, user_id: int) -> list[LevelProgress]:
    """One entry per level: best result so far and whether the player may start it."""
    rows = db.execute(
        select(
            GameResult.level_id,
            func.count(GameResult.id),
            func.max(GameResult.score),
            func.max(GameResult.stars_earned),
            func.max(case((GameResult.is_completed.is_(True), 1), else_=0)),
        )
        .where(GameResult.user_id == user_id)
        .group_by(GameResult.level_id)
    ).all()
    played = {level_id: (attempts, best, stars, done) for level_id, attempts, best, stars, done in rows}

    progress: list[LevelProgress] = []
    previous_completed = True  # level 1 is always open
    for level_id in sorted(LEVEL_CONFIGS):
        config = LEVEL_CONFIGS[level_id]
        attempts, best, stars, done = played.get(level_id, (0, 0, 0, 0))
        completed = bool(done)
        progress.append(
            LevelProgress(
                level_id=level_id,
                title=config["title"],
                difficulty=config["difficulty"],
                target_score=config["target_score"],
                best_score=int(best or 0),
                best_stars=int(stars or 0),
                attempts=attempts,
                is_completed=completed,
                is_unlocked=previous_completed or completed,
            )
        )
        previous_completed = completed
    return progress


def ranked_totals(db: Session) -> list[tuple[int, int]]:
    """(user_id, total) for every player with a game, best first.

    A player's total is the sum of their best score on each level, so replaying one
    easy level cannot climb the board. Ties go to the older account."""
    best_per_level = (
        select(
            GameResult.user_id.label("user_id"),
            func.max(GameResult.score).label("best"),
        )
        .group_by(GameResult.user_id, GameResult.level_id)
        .subquery()
    )
    total = func.sum(best_per_level.c.best).label("total")
    rows = db.execute(
        select(best_per_level.c.user_id, total)
        .group_by(best_per_level.c.user_id)
        .order_by(total.desc(), best_per_level.c.user_id)
    ).all()
    return [(row.user_id, int(row.total or 0)) for row in rows]

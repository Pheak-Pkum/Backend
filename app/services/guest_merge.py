from sqlalchemy.orm import Session

from app.api.v1.routes.levels import LEVEL_CONFIGS
from app.models import GameResult, MergedGuest, User
from app.schemas.game import GuestMergeIn, GuestMergeOut
from app.services.progress import calculate_stars, calculate_xp, stats_for_user

_POINTS_PER_PAIR = 100
_BOARD_MULTIPLIER = 2
_TIME_BONUS_PER_SECOND = 5


def merge_guest_progress(
    db: Session,
    current_user: User,
    payload: GuestMergeIn,
) -> GuestMergeOut:
    # 1. Idempotency check: do not merge the same guest_id twice for this user
    already_merged = (
        db.query(MergedGuest)
        .filter(
            MergedGuest.user_id == current_user.id,
            MergedGuest.guest_id == payload.guest_id,
        )
        .first()
    )
    if already_merged:
        return GuestMergeOut(
            guest_id=payload.guest_id,
            merged_count=0,
            skipped_already_merged=True,
            stats=stats_for_user(db, current_user.id),
        )

    merged_count = 0

    # 2. Best-Progress Wins per level_id (with the same server-side rules as POST /game/results)
    for item in payload.results:
        config = LEVEL_CONFIGS.get(item.level_id)
        if config is None:
            continue

        max_score = (
            config["pair_count"] * _BOARD_MULTIPLIER * _POINTS_PER_PAIR
            + config["time_limit_seconds"] * _TIME_BONUS_PER_SECOND
        )
        score = min(item.score, max_score)
        words_matched = min(item.words_matched, item.total_words)
        time_spent = min(item.time_spent_seconds, config["time_limit_seconds"])
        is_target_reached = score >= config["target_score"]
        stars = (
            item.stars_earned
            if item.is_completed and 1 <= item.stars_earned <= 3
            else calculate_stars(words_matched, item.total_words)
        )
        xp = calculate_xp(score, words_matched)

        existing = (
            db.query(GameResult)
            .filter(
                GameResult.user_id == current_user.id,
                GameResult.level_id == item.level_id,
            )
            .first()
        )

        if existing is None:
            db.add(
                GameResult(
                    user_id=current_user.id,
                    level_id=item.level_id,
                    score=score,
                    time_spent_seconds=time_spent,
                    words_matched=words_matched,
                    total_words=item.total_words,
                    is_completed=item.is_completed,
                    is_target_reached=is_target_reached,
                    stars_earned=stars,
                    xp_earned=xp,
                )
            )
        else:
            existing.score = max(existing.score, score)
            existing.stars_earned = max(existing.stars_earned, stars)
            existing.xp_earned = max(existing.xp_earned, xp)
            existing.is_completed = existing.is_completed or item.is_completed
            existing.is_target_reached = (
                existing.is_target_reached or is_target_reached
            )
        merged_count += 1

    # 3. Record guest_id so repeated requests stay safe
    db.add(MergedGuest(user_id=current_user.id, guest_id=payload.guest_id))
    db.commit()

    return GuestMergeOut(
        guest_id=payload.guest_id,
        merged_count=merged_count,
        skipped_already_merged=False,
        stats=stats_for_user(db, current_user.id),
    )
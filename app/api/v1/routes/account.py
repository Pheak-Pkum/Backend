from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from app.api.v1.routes.auth import USERS, _require_user

router = APIRouter()


class GameResultRequest(BaseModel):
    level_id: int
    score: int
    time_spent_seconds: int
    words_matched: int
    total_words: int
    is_completed: bool
    is_target_reached: bool
    stars_earned: int = 0
    xp_earned: int = 0


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = None
    email: str | None = None


@router.get("/users/me")
def get_profile(authorization: str | None = Header(default=None)) -> dict:
    user = _require_user(authorization)
    return {
        key: value
        for key, value in user.items()
        if key != "password"
    }


@router.put("/users/me")
def update_profile(
    payload: ProfileUpdateRequest,
    authorization: str | None = Header(default=None),
) -> dict:
    user = _require_user(authorization)
    if payload.full_name is not None:
        user["full_name"] = payload.full_name
    if payload.email is not None:
        user["email"] = payload.email
    return {key: value for key, value in user.items() if key != "password"}


@router.post("/game/results")
def submit_result(
    payload: GameResultRequest,
    authorization: str | None = Header(default=None),
) -> dict:
    user = _require_user(authorization)
    user["games_played"] = user.get("games_played", 0) + 1
    if payload.is_completed:
        user["games_won"] = user.get("games_won", 0) + 1
        user["xp"] = user.get("xp", 0) + payload.xp_earned
    user["total_score"] = max(user.get("total_score", 0), payload.score)
    return {"status": "saved", "result": payload.model_dump()}


@router.get("/users/stats")
def get_stats(authorization: str | None = Header(default=None)) -> dict:
    user = _require_user(authorization)
    completed = list(range(1, user.get("level", 1) + 1))
    games_played = user.get("games_played", 0)
    total_score = user.get("total_score", 0)
    return {
        "games_played": games_played,
        "games_won": user.get("games_won", 0),
        "total_score": total_score,
        "best_score": total_score,
        "average_score": float(total_score / games_played) if games_played else 0.0,
        "total_xp": user.get("xp", 0),
        "current_level": user.get("level", 1),
        "completed_levels": completed,
    }


@router.get("/leaderboard")
def leaderboard(limit: int = 50) -> list[dict]:
    entries = [
        {
            "rank": 0,
            "user_id": user["id"],
            "username": user["username"],
            "score": user.get("total_score", 0),
            "level": user.get("level", 1),
            "xp": user.get("xp", 0),
        }
        for user in USERS.values()
    ]
    entries.sort(key=lambda entry: entry["score"], reverse=True)
    for index, entry in enumerate(entries[:limit], start=1):
        entry["rank"] = index
    return entries[:limit]

from pydantic import BaseModel, Field


class GameResultIn(BaseModel):
    level_id: int
    score: int = Field(ge=0)
    time_spent_seconds: int = Field(ge=0)
    words_matched: int = Field(ge=0)
    total_words: int = Field(ge=0)
    is_completed: bool = False
    # Accepted for client compatibility; the server recomputes all three values.
    is_target_reached: bool = False
    stars_earned: int = Field(default=0, ge=0, le=3)
    xp_earned: int = 0


class UserStats(BaseModel):
    games_played: int = 0
    games_won: int = 0
    total_score: int = 0
    best_score: int = 0
    average_score: float = 0.0
    total_xp: int = 0
    current_level: int = 1
    completed_levels: list[int] = Field(default_factory=list)


class GameResultOut(BaseModel):
    id: int
    level_id: int
    score: int
    stars_earned: int
    xp_earned: int
    is_completed: bool
    is_target_reached: bool
    is_new_best: bool
    next_level_unlocked: int | None = None
    stats: UserStats


class LevelProgress(BaseModel):
    level_id: int
    title: str
    difficulty: str
    target_score: int
    best_score: int = 0
    best_stars: int = 0
    attempts: int = 0
    is_completed: bool = False
    is_unlocked: bool = False


class MyRank(BaseModel):
    # None until the player has finished at least one game.
    rank: int | None = None
    score: int = 0
    total_players: int = 0


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: int
    username: str
    score: int
    level: int
    xp: int
    avatar_url: str | None = None

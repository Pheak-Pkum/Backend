from pydantic import BaseModel, Field
from datetime import datetime
from typing import Literal


class LevelIn(BaseModel):
    title: str
    khmer_title: str | None = None
    difficulty: str
    category: str
    pair_count: int = Field(gt=0)
    grid_columns: int = Field(default=9, gt=0)
    max_add_rows: int = Field(default=2, ge=0)
    time_limit_seconds: int = Field(default=90, gt=0)
    target_score: int = Field(gt=0)


class LevelOut(LevelIn):
    id: int

    model_config = {"from_attributes": True}


class WordIn(BaseModel):
    khmer_word: str
    romanization: str
    khmer_definition: str | None = None
    english_meaning: str
    category: str


class WordOut(WordIn):
    id: int

    model_config = {"from_attributes": True}


class MatchAttemptIn(BaseModel):
    user_id: int | None = None
    level_id: int
    tile_a: str
    tile_b: str
    combined_word: str
    result_type: Literal["correct_category", "wrong_category", "invalid"]


class MatchAttemptOut(MatchAttemptIn):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}
from pydantic import BaseModel


class TilePiece(BaseModel):
    char: str
    is_dependent: bool = False


class WordEntry(BaseModel):
    id: str
    word: str
    romanization: str
    meaning_km: str
    meaning_en: str
    grade_level: int


class LevelSummary(BaseModel):
    id: int
    title: str
    difficulty: str
    piece_count: int
    time_limit_seconds: int = 60


class LevelDetail(LevelSummary):
    grid_columns: int = 9
    max_add_rows: int = 1
    target_score: int
    tiles: list[TilePiece]
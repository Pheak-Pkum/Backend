from pydantic import BaseModel, ConfigDict


class LevelSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    difficulty: str
    piece_count: int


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


class LevelDetail(LevelSummary):
    grid_columns: int = 9
    max_add_rows: int = 3
    target_score: int
    tiles: list[TilePiece]
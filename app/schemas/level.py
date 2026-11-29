from pydantic import BaseModel, ConfigDict


class LevelSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    difficulty: str
    piece_count: int

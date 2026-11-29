from fastapi import APIRouter

from app.schemas.level import LevelSummary

router = APIRouter()


@router.get("", response_model=list[LevelSummary])
def list_levels() -> list[LevelSummary]:
    return []

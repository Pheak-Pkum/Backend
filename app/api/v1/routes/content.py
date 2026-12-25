from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.content import LevelIn, LevelOut, WordIn, WordOut

from app.models.level import Level
from app.models.content import Word

from app.models.content import DictionaryWord, MatchAttempt, Word

from app.models.content import MatchAttempt, Word
from app.schemas.content import (
    LevelIn,
    LevelOut,
    MatchAttemptIn,
    MatchAttemptOut,
    WordIn,
    WordOut,
)

router = APIRouter()


# --- Levels ---
@router.get("/levels", response_model=list[LevelOut])
def list_levels(db: Session = Depends(get_db)):
    return db.scalars(select(Level).order_by(Level.id)).all()


@router.post("/levels", response_model=LevelOut, status_code=status.HTTP_201_CREATED)
def create_level(payload: LevelIn, db: Session = Depends(get_db)):
    level = Level(**payload.model_dump())
    db.add(level)
    db.commit()
    db.refresh(level)
    return level


@router.put("/levels/{level_id}", response_model=LevelOut)
def update_level(level_id: int, payload: LevelIn, db: Session = Depends(get_db)):
    level = db.get(Level, level_id)
    if level is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Level {level_id} not found")
    for key, value in payload.model_dump().items():
        setattr(level, key, value)
    db.commit()
    db.refresh(level)
    return level


# --- Words ---
@router.get("/words", response_model=list[WordOut])
def list_words(category: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Word).order_by(Word.id)
    if category:
        stmt = stmt.where(Word.category == category)
    return db.scalars(stmt).all()


@router.post("/words", response_model=WordOut, status_code=status.HTTP_201_CREATED)
def create_word(payload: WordIn, db: Session = Depends(get_db)):
    word = Word(**payload.model_dump())
    db.add(word)
    db.commit()
    db.refresh(word)
    return word


@router.put("/words/{word_id}", response_model=WordOut)
def update_word(word_id: int, payload: WordIn, db: Session = Depends(get_db)):
    word = db.get(Word, word_id)
    if word is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Word {word_id} not found")
    for key, value in payload.model_dump().items():
        setattr(word, key, value)
    db.commit()
    db.refresh(word)
    return word


@router.post("/words/bulk", response_model=dict)
def bulk_create_words(payload: list[WordIn], db: Session = Depends(get_db)):
    existing = set(db.scalars(select(Word.khmer_word)).all())
    added = 0
    for item in payload:
        if item.khmer_word not in existing:
            db.add(Word(**item.model_dump()))
            existing.add(item.khmer_word)
            added += 1
    db.commit()
    return {"added": added, "skipped_duplicates": len(payload) - added}


@router.post(
    "/attempts",
    response_model=MatchAttemptOut,
    status_code=status.HTTP_201_CREATED,
)
def log_match_attempt(payload: MatchAttemptIn, db: Session = Depends(get_db)):
    attempt = MatchAttempt(**payload.model_dump())
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt


@router.get("/attempts", response_model=list[MatchAttemptOut])
def list_match_attempts(
    level_id: int | None = None,
    result_type: str | None = None,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    stmt = select(MatchAttempt).order_by(MatchAttempt.created_at.desc()).limit(limit)
    if level_id is not None:
        stmt = stmt.where(MatchAttempt.level_id == level_id)
    if result_type:
        stmt = stmt.where(MatchAttempt.result_type == result_type)
    return db.scalars(stmt).all()


@router.get("/dictionary/check")
def check_khmer_word(word: str, db: Session = Depends(get_db)):
    exists = db.scalar(
        select(DictionaryWord.id).where(DictionaryWord.khmer_word == word)
    ) is not None
    return {"word": word, "exists": exists}
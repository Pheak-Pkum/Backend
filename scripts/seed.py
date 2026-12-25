import sys
from pathlib import Path

# Allow running from Backend/ root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select
from app.db.session import SessionLocal
from app.models.content import Word
from app.api.v1.routes.levels import WORD_POOL, LEVEL_CONFIGS


def _infer_category(word_id: str) -> str:
    """Match each word to its level category based on LEVEL_CONFIGS."""
    for lvl_id, cfg in LEVEL_CONFIGS.items():
        if "word_ids" in cfg and word_id in cfg["word_ids"]:
            if lvl_id == 1:
                return "Family & People"
            if lvl_id == 2:
                return "Animals"
            if lvl_id == 3:
                return "Daily Life"
            if lvl_id == 4:
                return "Nature & Sky"
    return "Subscripts & Mixed"


def seed_words() -> None:
    db = SessionLocal()
    try:
        existing = set(db.scalars(select(Word.khmer_word)).all())
        added = 0

        for w in WORD_POOL:
            if w["word"] in existing:
                continue
            db.add(
                Word(
                    khmer_word=w["word"],
                    romanization=w["romanization"],
                    khmer_definition=w["meaning_km"],
                    english_meaning=w["meaning_en"],
                    category=_infer_category(w["id"]),
                )
            )
            existing.add(w["word"])
            added += 1

        db.commit()
        print(f"Done! Added {added} words ({len(WORD_POOL) - added} already existed).")
    finally:
        db.close()


if __name__ == "__main__":
    seed_words()
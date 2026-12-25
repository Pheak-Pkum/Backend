import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db.base import Base
from app.db.session import SessionLocal, engine

from sqlalchemy import select
from app.db.session import SessionLocal
from app.models.content import DictionaryWord

DATA_FILE = Path(__file__).resolve().parent.parent / "app" / "data" / "SBBICkm_KH.txt"


def clean_khmer(text: str) -> str:
    return re.sub(r"[\u200B-\u200D\uFEFF]", "", text).strip()


def import_dictionary() -> None:
    if not DATA_FILE.exists():
        print(f"File not found: {DATA_FILE}")
        return

    Base.metadata.create_all(bind=engine)


    db = SessionLocal()
    try:
        existing = set(db.scalars(select(DictionaryWord.khmer_word)).all())
        to_add: list[DictionaryWord] = []

        with DATA_FILE.open("r", encoding="utf-8", errors="ignore") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line:
                    continue
                # Take headword before tab or first separator
                headword = clean_khmer(re.split(r"[\t:]", line, maxsplit=1)[0])
                if not headword or headword in existing:
                    continue
                existing.add(headword)
                to_add.append(DictionaryWord(khmer_word=headword, source="chuon_nath"))

        db.bulk_save_objects(to_add)
        db.commit()
        print(f"Done! Imported {len(to_add)} Chuon Nath words.")
    finally:
        db.close()


if __name__ == "__main__":
    import_dictionary()
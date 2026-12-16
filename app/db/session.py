import threading
from collections.abc import Generator
from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.base import Base

_DEFAULT_SQLITE_PATH = Path(__file__).resolve().parents[2] / "matching_words.db"


def create_database_engine() -> Engine:
    database_url = get_settings().database_url
    if database_url is None:
        # Local development fallback: no PostgreSQL required.
        return create_engine(
            f"sqlite:///{_DEFAULT_SQLITE_PATH.as_posix()}",
            connect_args={"check_same_thread": False},
        )
    return create_engine(database_url, pool_pre_ping=True)


engine = create_database_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

_tables_ready = False
_tables_lock = threading.Lock()


def init_db() -> None:
    """Create missing tables once, on first database use (never at import or startup)."""
    global _tables_ready
    if _tables_ready:
        return
    with _tables_lock:
        if not _tables_ready:
            import app.models  # noqa: F401  (registers every table on Base.metadata)

            Base.metadata.create_all(bind=engine)
            _tables_ready = True


def get_db() -> Generator[Session, None, None]:
    init_db()
    with SessionLocal() as session:
        yield session

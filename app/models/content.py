from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from app.db.base import Base


class Word(Base):
    __tablename__ = "words"

    id = Column(Integer, primary_key=True, index=True)
    khmer_word = Column(String(100), nullable=False, unique=True, index=True)
    romanization = Column(String(100), nullable=False)
    khmer_definition = Column(Text, nullable=True)
    english_meaning = Column(String(200), nullable=False)
    category = Column(String(50), nullable=False, index=True)


class MatchAttempt(Base):
    __tablename__ = "match_attempts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    level_id = Column(Integer, nullable=False, index=True)
    tile_a = Column(String(50), nullable=False)
    tile_b = Column(String(50), nullable=False)
    combined_word = Column(String(100), nullable=False, index=True)
    # "correct_category", "wrong_category", or "invalid"
    result_type = Column(String(30), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class DictionaryWord(Base):
    __tablename__ = "dictionary_words"

    id = Column(Integer, primary_key=True, index=True)
    khmer_word = Column(String(150), nullable=False, unique=True, index=True)
    source = Column(String(50), default="chuon_nath", nullable=False)
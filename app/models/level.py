from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Level(Base):
    __tablename__ = "levels"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    difficulty: Mapped[str] = mapped_column(String(32), default="beginner")
    sort_order: Mapped[int] = mapped_column(Integer, unique=True)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    pieces: Mapped[list["WordPiece"]] = relationship(
        back_populates="level",
        cascade="all, delete-orphan",
        order_by="WordPiece.position",
    )

    @property
    def piece_count(self) -> int:
        return len(self.pieces)


class WordPiece(Base):
    __tablename__ = "word_pieces"
    __table_args__ = (UniqueConstraint("level_id", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    level_id: Mapped[int] = mapped_column(ForeignKey("levels.id", ondelete="CASCADE"))
    text: Mapped[str] = mapped_column(String(64))
    pair_key: Mapped[str] = mapped_column(String(64))
    position: Mapped[int] = mapped_column(Integer)
    level: Mapped[Level] = relationship(back_populates="pieces")

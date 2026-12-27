from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint

from app.db.base import Base  # adjust if your Base is in app.db.session


class MergedGuest(Base):
    __tablename__ = "merged_guests"
    __table_args__ = (
        UniqueConstraint("user_id", "guest_id", name="uq_user_guest_merge"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    guest_id = Column(String(64), nullable=False, index=True)
    merged_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
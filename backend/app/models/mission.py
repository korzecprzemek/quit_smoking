from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint, true
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import utcnow
from app.db.base import Base
from app.db.types import UTCDateTime


class MissionDefinition(Base):
    """Catalogue entry (seeded at startup, see app/db/seed.py)."""

    __tablename__ = "mission_definitions"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True)
    kind: Mapped[str] = mapped_column(String(10), index=True)  # daily | weekly | sos
    category: Mapped[str] = mapped_column(String(30))
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text)
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    xp_reward: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    token_reward: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    # Weekly missions only: which event feeds `progress` and how much finishes it.
    metric: Mapped[str | None] = mapped_column(String(30))
    target: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())


class UserMission(Base):
    """A mission assigned to a user for one day (daily) or one week (weekly)."""

    __tablename__ = "user_missions"
    __table_args__ = (UniqueConstraint("user_id", "definition_id", "period_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    definition_id: Mapped[int] = mapped_column(
        ForeignKey("mission_definitions.id", ondelete="CASCADE")
    )
    kind: Mapped[str] = mapped_column(String(10))
    # daily: local day "2026-11-24"; weekly: the Monday of that week, same format.
    period_key: Mapped[str] = mapped_column(String(10), index=True)
    status: Mapped[str] = mapped_column(String(20), default="assigned")
    progress: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    target: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    xp_awarded: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    tokens_awarded: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    assigned_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

from datetime import datetime

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import utcnow
from app.db.base import Base
from app.db.types import UTCDateTime


class Craving(Base):
    """An SOS session; also the entry of the user's private craving journal."""

    __tablename__ = "cravings"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    substance_id: Mapped[int | None] = mapped_column(
        ForeignKey("substances.id", ondelete="SET NULL"), index=True
    )
    intensity: Mapped[int] = mapped_column(Integer)  # 1-10
    trigger: Mapped[str | None] = mapped_column(String(20))
    trigger_note: Mapped[str | None] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(20), default="active")
    exercise_id: Mapped[int | None] = mapped_column(
        ForeignKey("mission_definitions.id", ondelete="SET NULL")
    )
    note: Mapped[str | None] = mapped_column(Text)  # private journal entry
    xp_awarded: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, index=True)
    resolved_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

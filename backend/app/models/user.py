from datetime import date, datetime, time

from sqlalchemy import Boolean, Date, Integer, String, Time, false
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import utcnow
from app.db.base import Base
from app.db.types import UTCDateTime


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str | None] = mapped_column(String(80))
    webauthn_user_handle: Mapped[str | None] = mapped_column(String(64), unique=True, index=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # IANA zone; decides where "today" starts for streaks, missions and limits.
    timezone: Mapped[str] = mapped_column(String(64), default="Europe/Warsaw")
    notification_time: Mapped[time | None] = mapped_column(Time)
    onboarding_completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    # Gamification state (the ledgers behind it live in xp_events / token_transactions).
    xp: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    tokens: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    # Streak: consecutive days with at least one "activity" (declaration or mission).
    streak_current: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    streak_best: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    streak_last_active_on: Mapped[date | None] = mapped_column(Date)
    streak_freezes: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    # Set when a streak was just lost and can still be repaired (24 h window).
    streak_repair_value: Mapped[int | None] = mapped_column(Integer)
    streak_repair_deadline: Mapped[datetime | None] = mapped_column(UTCDateTime)

    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

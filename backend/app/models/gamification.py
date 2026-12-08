from datetime import date, datetime

from sqlalchemy import Date, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import utcnow
from app.db.base import Base
from app.db.types import UTCDateTime


class XpEvent(Base):
    """XP ledger. Also used to enforce the daily limits per source."""

    __tablename__ = "xp_events"
    __table_args__ = (
        Index("ix_xp_events_user_day_source", "user_id", "day", "source"),
        # `ref` makes one-off awards (e.g. "week 2 of this abstinence") idempotent.
        UniqueConstraint("user_id", "source", "ref"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    source: Mapped[str] = mapped_column(String(30))
    amount: Mapped[int] = mapped_column(Integer)
    day: Mapped[date] = mapped_column(Date)  # the user's local day
    ref: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class TokenTransaction(Base):
    """Token ledger: positive = earned, negative = spent."""

    __tablename__ = "token_transactions"
    __table_args__ = (UniqueConstraint("user_id", "reason", "ref"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    amount: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(30))  # badge | weekly_mission | streak_freeze
    ref: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class UserBadge(Base):
    __tablename__ = "user_badges"
    __table_args__ = (UniqueConstraint("user_id", "code", "scope_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    code: Mapped[str] = mapped_column(String(50))
    # "global" or "substance:<id>"; a plain column so the unique constraint also works
    # for badges that are not tied to a substance (NULLs are never equal in SQL).
    scope_key: Mapped[str] = mapped_column(String(30), default="global")
    substance_id: Mapped[int | None] = mapped_column(
        ForeignKey("substances.id", ondelete="CASCADE")
    )
    earned_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class StreakEvent(Base):
    __tablename__ = "streak_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(20))
    value: Mapped[int | None] = mapped_column(Integer)  # streak length concerned
    day: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class DailyDeclaration(Base):
    """ "Today I stay free" - the daily declaration (+5 XP, counts for the streak)."""

    __tablename__ = "daily_declarations"
    __table_args__ = (UniqueConstraint("user_id", "day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    day: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

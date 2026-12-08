from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Float, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.clock import utcnow
from app.db.base import Base
from app.db.types import UTCDateTime


class Substance(Base):
    """One substance the user quits (cigarettes, vape, alcohol, ...)."""

    __tablename__ = "substances"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(80))
    reason: Mapped[str] = mapped_column(Text)

    quit_at: Mapped[datetime] = mapped_column(UTCDateTime)  # original quit date, never changes
    daily_use: Mapped[float] = mapped_column(Float)  # doses per day before quitting
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))  # price of ONE dose

    # Start of the *current* abstinence. Equals quit_at until the first relapse.
    abstinence_started_at: Mapped[datetime] = mapped_column(UTCDateTime)
    # Seconds of all abstinence periods that were ended by a relapse. Together with the
    # current period this gives the total used for savings (a relapse does not erase them).
    prior_abstinence_seconds: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    best_abstinence_seconds: Mapped[int] = mapped_column(  # the record
        BigInteger, default=0, server_default="0"
    )
    relapse_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    # Full weeks of the current abstinence that already earned the weekly XP bonus.
    weeks_awarded: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)


class Relapse(Base):
    """A slip. Resets only the abstinence counter of one substance."""

    __tablename__ = "relapses"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    substance_id: Mapped[int] = mapped_column(
        ForeignKey("substances.id", ondelete="CASCADE"), index=True
    )
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime)
    # The abstinence period this relapse ended: [abstinence_started_at, occurred_at].
    abstinence_started_at: Mapped[datetime] = mapped_column(UTCDateTime)
    abstinence_seconds: Mapped[int] = mapped_column(BigInteger)
    trigger: Mapped[str | None] = mapped_column(String(20))
    reflection: Mapped[str | None] = mapped_column(Text)
    craving_id: Mapped[int | None] = mapped_column(
        ForeignKey("cravings.id", ondelete="SET NULL"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

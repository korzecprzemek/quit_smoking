"""Abstinence / savings maths. Pure functions plus two small queries."""

import math
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.substance import Relapse, Substance
from app.services.rules import SECONDS_PER_DAY, SECONDS_PER_WEEK


def current_abstinence_seconds(substance: Substance, now: datetime) -> int:
    """Seconds of the running abstinence; 0 if the quit date is still in the future."""
    return max(0, int((now - substance.abstinence_started_at).total_seconds()))


def record_seconds(substance: Substance, now: datetime) -> int:
    return max(substance.best_abstinence_seconds, current_abstinence_seconds(substance, now))


def total_abstinent_seconds(substance: Substance, now: datetime) -> int:
    return substance.prior_abstinence_seconds + current_abstinence_seconds(substance, now)


def doses_avoided(seconds: float, daily_use: float) -> int:
    return max(0, math.floor(seconds / SECONDS_PER_DAY * daily_use))


def money_for(doses: int, unit_price) -> float:
    return round(doses * float(unit_price), 2)


@dataclass(frozen=True)
class SubstanceStats:
    abstinence_seconds: int
    record_seconds: int
    total_abstinent_seconds: int
    doses_avoided: int
    money_saved: float
    weeks_survived: int


def substance_stats(substance: Substance, now: datetime) -> SubstanceStats:
    current = current_abstinence_seconds(substance, now)
    total = substance.prior_abstinence_seconds + current
    doses = doses_avoided(total, substance.daily_use)
    return SubstanceStats(
        abstinence_seconds=current,
        record_seconds=max(substance.best_abstinence_seconds, current),
        total_abstinent_seconds=total,
        doses_avoided=doses,
        money_saved=money_for(doses, substance.unit_price),
        weeks_survived=current // SECONDS_PER_WEEK,
    )


@dataclass(frozen=True)
class UserTotals:
    money_saved: float
    doses_avoided: int


def user_totals(substances: list[Substance], now: datetime) -> UserTotals:
    stats = [substance_stats(s, now) for s in substances]
    return UserTotals(
        money_saved=round(sum(s.money_saved for s in stats), 2),
        doses_avoided=sum(s.doses_avoided for s in stats),
    )


def abstinent_overlap_seconds(
    substance: Substance,
    relapses: list[Relapse],
    window_start: datetime,
    window_end: datetime,
    now: datetime,
) -> int:
    """Abstinent seconds of `substance` inside [window_start, window_end)."""
    intervals = [(r.abstinence_started_at, r.occurred_at) for r in relapses]
    intervals.append((substance.abstinence_started_at, now))
    total = 0.0
    for start, end in intervals:
        overlap = min(end, window_end) - max(start, window_start)
        total += max(0.0, overlap.total_seconds())
    return int(total)


def load_substances(db: Session, user_id: int) -> list[Substance]:
    return list(
        db.scalars(select(Substance).where(Substance.user_id == user_id).order_by(Substance.id))
    )

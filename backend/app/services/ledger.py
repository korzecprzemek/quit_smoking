"""XP, levels and tokens: the only place that changes `user.xp` / `user.tokens`."""

import math
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.models.enums import XpSource
from app.models.gamification import TokenTransaction, XpEvent
from app.models.user import User
from app.services.rules import XP_LEVEL_STEP, XP_RULES
from app.services.timeutil import local_day

# ---------------------------------------------------------------- levels


def level_start_xp(level: int) -> int:
    return XP_LEVEL_STEP * level * (level - 1)


def level_for_xp(xp: int) -> int:
    xp = max(0, xp)
    level = max(1, int((1 + math.sqrt(1 + 4 * xp / XP_LEVEL_STEP)) / 2))
    while level_start_xp(level + 1) <= xp:  # guard against float rounding
        level += 1
    while level > 1 and level_start_xp(level) > xp:
        level -= 1
    return level


@dataclass(frozen=True)
class LevelInfo:
    level: int
    xp: int
    level_start_xp: int
    next_level_xp: int
    xp_into_level: int
    xp_to_next: int


def level_info(xp: int) -> LevelInfo:
    level = level_for_xp(xp)
    start, nxt = level_start_xp(level), level_start_xp(level + 1)
    return LevelInfo(level, xp, start, nxt, xp - start, nxt - xp)


# -------------------------------------------------------------------- XP


def award_xp(
    db: Session,
    user: User,
    source: XpSource,
    now: datetime,
    *,
    ref: str | None = None,
    amount: int | None = None,
) -> int:
    """Give XP for `source`, honouring its daily limit. Returns the XP granted (0 if capped).

    `ref` makes the award idempotent: the same (source, ref) is never paid twice.
    """
    rule = XP_RULES[source]
    day = local_day(user, now)
    if ref is not None and db.scalar(
        select(XpEvent.id).where(
            XpEvent.user_id == user.id, XpEvent.source == source, XpEvent.ref == ref
        )
    ):
        return 0
    if rule.daily_limit is not None:
        used = db.scalar(
            select(func.count())
            .select_from(XpEvent)
            .where(XpEvent.user_id == user.id, XpEvent.day == day, XpEvent.source == source)
        )
        if used >= rule.daily_limit:
            return 0
    granted = rule.amount if amount is None else amount
    if granted <= 0:
        return 0
    db.add(XpEvent(user_id=user.id, source=source, amount=granted, day=day, ref=ref))
    user.xp += granted
    db.flush()
    return granted


# ---------------------------------------------------------------- tokens


def grant_tokens(db: Session, user: User, amount: int, reason: str, ref: str | None = None) -> int:
    """Credit tokens; (reason, ref) is idempotent. Returns tokens granted."""
    if amount <= 0:
        return 0
    if ref is not None and db.scalar(
        select(TokenTransaction.id).where(
            TokenTransaction.user_id == user.id,
            TokenTransaction.reason == reason,
            TokenTransaction.ref == ref,
        )
    ):
        return 0
    db.add(TokenTransaction(user_id=user.id, amount=amount, reason=reason, ref=ref))
    user.tokens += amount
    db.flush()
    return amount


def spend_tokens(db: Session, user: User, amount: int, reason: str) -> None:
    if user.tokens < amount:
        raise ConflictError(
            f"Za mało żetonów (potrzeba {amount}, masz {user.tokens})",
            code="insufficient_tokens",
        )
    db.add(TokenTransaction(user_id=user.id, amount=-amount, reason=reason))
    user.tokens -= amount
    db.flush()

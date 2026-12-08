"""Streak ("passa").

A day counts when the user did at least one *activity*: the daily declaration
or a completed daily mission. A relapse does NOT touch the streak.

Days are evaluated lazily (`sync_streak` runs on every request that reads or
changes progress), so no background job is needed:

* a missed day is bridged by a streak freeze, if the user owns enough of them;
* otherwise the streak is lost. If exactly one day was missed, it can be
  repaired for 24 h (until the end of the day after the missed one) by
  completing REPAIR_MISSIONS_REQUIRED daily missions ("double mission").
"""

from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.models.enums import MissionKind, MissionStatus, StreakEventKind
from app.models.gamification import StreakEvent
from app.models.mission import UserMission
from app.models.user import User
from app.services.ledger import spend_tokens
from app.services.rules import FREEZE_PRICE_TOKENS, MAX_FREEZES, REPAIR_MISSIONS_REQUIRED
from app.services.timeutil import local_day, local_midnight_utc


def _log(db: Session, user: User, kind: StreakEventKind, day: date, value: int | None) -> None:
    db.add(StreakEvent(user_id=user.id, kind=kind, day=day, value=value))


def sync_streak(db: Session, user: User, now: datetime) -> None:
    today = local_day(user, now)

    if user.streak_repair_deadline is not None and now >= user.streak_repair_deadline:
        user.streak_repair_value = None
        user.streak_repair_deadline = None

    last = user.streak_last_active_on
    if last is None:
        return
    missed = (today - last).days - 1
    if missed <= 0:
        return

    if missed <= user.streak_freezes:
        user.streak_freezes -= missed
        for i in range(missed):
            _log(
                db,
                user,
                StreakEventKind.freeze_used,
                last + timedelta(days=i + 1),
                user.streak_current,
            )
        user.streak_last_active_on = today - timedelta(days=1)
        return

    lost = user.streak_current
    _log(db, user, StreakEventKind.broken, last + timedelta(days=1), lost)
    user.streak_current = 0
    user.streak_last_active_on = None
    if missed == 1 and lost > 0:
        user.streak_repair_value = lost
        # Lost at the start of today; 24 h later is the start of tomorrow.
        user.streak_repair_deadline = local_midnight_utc(user, today + timedelta(days=1))


def record_activity(db: Session, user: User, now: datetime) -> None:
    """Count today for the streak (idempotent within a day)."""
    sync_streak(db, user, now)
    today = local_day(user, now)
    last = user.streak_last_active_on
    if last is not None and last >= today:
        return
    user.streak_current = 1 if last is None else user.streak_current + 1
    user.streak_last_active_on = today
    user.streak_best = max(user.streak_best, user.streak_current)


def completed_daily_missions_today(db: Session, user: User, now: datetime) -> int:
    return db.scalar(
        select(func.count())
        .select_from(UserMission)
        .where(
            UserMission.user_id == user.id,
            UserMission.kind == MissionKind.daily,
            UserMission.period_key == local_day(user, now).isoformat(),
            UserMission.status == MissionStatus.completed,
        )
    )


def repair_available(user: User, now: datetime) -> bool:
    return (
        user.streak_repair_value is not None
        and user.streak_repair_deadline is not None
        and now < user.streak_repair_deadline
    )


def try_repair(db: Session, user: User, now: datetime) -> bool:
    """Restore the lost streak once enough daily missions are done. Returns True if repaired."""
    if not repair_available(user, now):
        return False
    if completed_daily_missions_today(db, user, now) < REPAIR_MISSIONS_REQUIRED:
        return False
    lost = user.streak_repair_value
    # The missed day is bridged (not counted); today's activity is already in `current`.
    user.streak_current += lost
    user.streak_best = max(user.streak_best, user.streak_current)
    user.streak_repair_value = None
    user.streak_repair_deadline = None
    _log(db, user, StreakEventKind.repaired, local_day(user, now), lost)
    return True


def buy_freeze(db: Session, user: User, now: datetime) -> None:
    if user.streak_freezes >= MAX_FREEZES:
        raise ConflictError(
            f"Możesz mieć maksymalnie {MAX_FREEZES} zamrożenia", code="freeze_limit_reached"
        )
    spend_tokens(db, user, FREEZE_PRICE_TOKENS, "streak_freeze")
    user.streak_freezes += 1
    _log(db, user, StreakEventKind.freeze_bought, local_day(user, now), None)


def recent_events(db: Session, user: User, limit: int = 10) -> list[StreakEvent]:
    return list(
        db.scalars(
            select(StreakEvent)
            .where(StreakEvent.user_id == user.id)
            .order_by(StreakEvent.id.desc())
            .limit(limit)
        )
    )

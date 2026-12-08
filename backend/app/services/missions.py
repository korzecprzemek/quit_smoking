"""Daily missions (random, +XP), weekly missions (metric-driven, +tokens), SOS exercises."""

import random
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models.enums import MissionKind, MissionStatus, XpSource
from app.models.mission import MissionDefinition, UserMission
from app.models.user import User
from app.services import streak
from app.services.ledger import award_xp, grant_tokens
from app.services.rules import DAILY_MISSIONS_PER_DAY
from app.services.timeutil import local_day, monday_of
from app.services.tracker import ActionTracker

MissionRow = tuple[UserMission, MissionDefinition]


def period_key(user: User, kind: MissionKind, now: datetime) -> str:
    today = local_day(user, now)
    return (monday_of(today) if kind == MissionKind.weekly else today).isoformat()


def list_missions(db: Session, user: User, kind: MissionKind, key: str) -> list[MissionRow]:
    rows = db.execute(
        select(UserMission, MissionDefinition)
        .join(MissionDefinition, MissionDefinition.id == UserMission.definition_id)
        .where(
            UserMission.user_id == user.id,
            UserMission.kind == kind,
            UserMission.period_key == key,
        )
        .order_by(UserMission.id)
    ).all()
    return [(um, d) for um, d in rows]


def _assign(
    db: Session, user: User, kind: MissionKind, key: str, definitions: list[MissionDefinition]
) -> None:
    try:
        # Savepoint: two concurrent requests may both try to assign; the unique
        # constraint lets one win and the other simply reads the result.
        with db.begin_nested():
            for d in definitions:
                db.add(
                    UserMission(
                        user_id=user.id,
                        definition_id=d.id,
                        kind=kind,
                        period_key=key,
                        target=d.target,
                    )
                )
    except IntegrityError:
        pass


def ensure_daily_missions(db: Session, user: User, now: datetime) -> list[MissionRow]:
    key = period_key(user, MissionKind.daily, now)
    rows = list_missions(db, user, MissionKind.daily, key)
    if rows:
        return rows
    pool = list(
        db.scalars(
            select(MissionDefinition).where(
                MissionDefinition.kind == MissionKind.daily, MissionDefinition.is_active
            )
        )
    )
    chosen = random.sample(pool, min(DAILY_MISSIONS_PER_DAY, len(pool)))
    _assign(db, user, MissionKind.daily, key, chosen)
    return list_missions(db, user, MissionKind.daily, key)


def ensure_weekly_missions(db: Session, user: User, now: datetime) -> list[MissionRow]:
    key = period_key(user, MissionKind.weekly, now)
    rows = list_missions(db, user, MissionKind.weekly, key)
    if rows:
        return rows
    pool = list(
        db.scalars(
            select(MissionDefinition)
            .where(MissionDefinition.kind == MissionKind.weekly, MissionDefinition.is_active)
            .order_by(MissionDefinition.id)
        )
    )
    _assign(db, user, MissionKind.weekly, key, pool)
    return list_missions(db, user, MissionKind.weekly, key)


def pick_sos_exercise(db: Session) -> MissionDefinition | None:
    pool = list(
        db.scalars(
            select(MissionDefinition).where(
                MissionDefinition.kind == MissionKind.sos, MissionDefinition.is_active
            )
        )
    )
    return random.choice(pool) if pool else None


def bump_metric(db: Session, user: User, metric: str, now: datetime, amount: int = 1) -> None:
    """Advance this week's missions fed by `metric`; completing one pays its tokens."""
    for um, d in ensure_weekly_missions(db, user, now):
        if d.metric != metric or um.status == MissionStatus.completed:
            continue
        um.progress = min(um.target, um.progress + amount)
        if um.progress >= um.target:
            um.status = MissionStatus.completed
            um.completed_at = now
            um.tokens_awarded = grant_tokens(
                db, user, d.token_reward, "weekly_mission", ref=f"mission:{um.id}"
            )
            um.xp_awarded = 0


def complete_daily_mission(
    db: Session, user: User, mission_id: int, now: datetime, tracker: ActionTracker
) -> MissionRow:
    um = db.get(UserMission, mission_id)
    if um is None or um.user_id != user.id:
        raise NotFoundError("Nie znaleziono misji")
    if um.kind != MissionKind.daily:
        raise ConflictError(
            "Misje tygodniowe i ćwiczenia SOS zalicza się automatycznie", code="not_completable"
        )
    if um.status == MissionStatus.completed:
        raise ConflictError("Misja jest już wykonana", code="already_completed")
    if um.period_key != period_key(user, MissionKind.daily, now):
        raise ConflictError("Ta misja dotyczyła innego dnia", code="mission_expired")

    definition = db.get(MissionDefinition, um.definition_id)
    um.status = MissionStatus.completed
    um.completed_at = now
    um.progress = um.target
    um.xp_awarded = award_xp(db, user, XpSource.mission, now, amount=definition.xp_reward)
    um.tokens_awarded = grant_tokens(
        db, user, definition.token_reward, "daily_mission", ref=f"mission:{um.id}"
    )
    db.flush()

    streak.record_activity(db, user, now)
    bump_metric(db, user, "missions_completed", now)
    streak.try_repair(db, user, now)
    return um, definition


def previous_week_key(user: User, now: datetime) -> str:
    return (monday_of(local_day(user, now)) - timedelta(days=7)).isoformat()

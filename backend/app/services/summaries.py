"""Weekly summary ("Koniec tygodnia"), computed on demand from the raw records."""

from collections import Counter
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.models.craving import Craving
from app.models.enums import CravingStatus, MissionKind, MissionStatus
from app.models.gamification import DailyDeclaration, XpEvent
from app.models.mission import UserMission
from app.models.substance import Relapse, Substance
from app.models.user import User
from app.services import stats
from app.services.timeutil import local_day, local_midnight_utc, monday_of

METRICS = (
    "cravings_survived",
    "cravings_total",
    "relapses",
    "money_saved",
    "doses_avoided",
    "missions_completed",
    "declarations",
    "xp_gained",
)


def resolve_week_start(user: User, requested: date | None, now: datetime) -> date:
    """Default: the last *completed* week. Otherwise a Monday that is not in the future."""
    this_monday = monday_of(local_day(user, now))
    if requested is None:
        return this_monday - timedelta(days=7)
    if requested.weekday() != 0:
        raise DomainError(
            "week_start musi być poniedziałkiem", code="invalid_week", status_code=422
        )
    if requested > this_monday:
        raise DomainError(
            "Ten tydzień jeszcze się nie rozpoczął", code="invalid_week", status_code=422
        )
    return requested


def _week_metrics(
    db: Session,
    user: User,
    monday: date,
    now: datetime,
    substances: list[Substance],
    relapses: list[Relapse],
) -> dict:
    start = local_midnight_utc(user, monday)
    end = local_midnight_utc(user, monday + timedelta(days=7))
    last_day = monday + timedelta(days=6)

    cravings = list(
        db.scalars(
            select(Craving).where(
                Craving.user_id == user.id, Craving.started_at >= start, Craving.started_at < end
            )
        )
    )
    week_relapses = [r for r in relapses if start <= r.occurred_at < end]

    triggers = Counter(c.trigger for c in cravings if c.trigger)
    triggers.update(r.trigger for r in week_relapses if r.trigger)
    top = triggers.most_common(1)

    doses = 0
    money = 0.0
    for s in substances:
        mine = [r for r in relapses if r.substance_id == s.id]
        seconds = stats.abstinent_overlap_seconds(s, mine, start, end, now)
        d = stats.doses_avoided(seconds, s.daily_use)
        doses += d
        money += stats.money_for(d, s.unit_price)

    missions_done = db.scalar(
        select(func.count())
        .select_from(UserMission)
        .where(
            UserMission.user_id == user.id,
            UserMission.kind == MissionKind.daily,
            UserMission.status == MissionStatus.completed,
            UserMission.completed_at >= start,
            UserMission.completed_at < end,
        )
    )
    declarations = db.scalar(
        select(func.count())
        .select_from(DailyDeclaration)
        .where(
            DailyDeclaration.user_id == user.id,
            DailyDeclaration.day >= monday,
            DailyDeclaration.day <= last_day,
        )
    )
    xp = db.scalar(
        select(func.coalesce(func.sum(XpEvent.amount), 0)).where(
            XpEvent.user_id == user.id, XpEvent.day >= monday, XpEvent.day <= last_day
        )
    )

    return {
        "week_start": monday,
        "week_end": last_day,
        "cravings_survived": sum(c.status == CravingStatus.survived for c in cravings),
        "cravings_total": len(cravings),
        "relapses": len(week_relapses),
        "money_saved": round(money, 2),
        "doses_avoided": doses,
        "missions_completed": missions_done,
        "declarations": declarations,
        "xp_gained": xp,
        "top_trigger": top[0][0] if top else None,
        "top_trigger_count": top[0][1] if top else 0,
    }


def weekly_summary(db: Session, user: User, requested: date | None, now: datetime) -> dict:
    monday = resolve_week_start(user, requested, now)
    substances = stats.load_substances(db, user.id)
    relapses = list(db.scalars(select(Relapse).where(Relapse.user_id == user.id)))

    current = _week_metrics(db, user, monday, now, substances, relapses)
    previous = _week_metrics(db, user, monday - timedelta(days=7), now, substances, relapses)
    return {
        "is_complete": monday + timedelta(days=7) <= local_day(user, now),
        "current": current,
        "previous": previous,
        "change": {
            m: round(current[m] - previous[m], 2)
            if m == "money_saved"
            else current[m] - previous[m]
            for m in METRICS
        },
    }

from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, DomainError
from app.models.craving import Craving
from app.models.enums import CravingStatus, SubstanceType, Trigger, XpSource
from app.models.substance import Relapse, Substance
from app.models.user import User
from app.services.common import get_owned
from app.services.ledger import award_xp
from app.services.rules import SECONDS_PER_WEEK
from app.services.stats import current_abstinence_seconds
from app.services.tracker import ActionTracker

DEFAULT_NAMES = {
    SubstanceType.cigarettes: "Papierosy",
    SubstanceType.vape: "Vape",
    SubstanceType.snus: "Snus",
    SubstanceType.alcohol: "Alkohol",
    SubstanceType.other: "Inna używka",
}


def create_substance(
    db: Session,
    user: User,
    *,
    type: SubstanceType,
    name: str | None,
    quit_at: datetime,
    daily_use: float,
    unit_price: float,
    reason: str,
) -> Substance:
    substance = Substance(
        user_id=user.id,
        type=type,
        name=(name or "").strip() or DEFAULT_NAMES[type],
        reason=reason.strip(),
        quit_at=quit_at,
        abstinence_started_at=quit_at,
        daily_use=daily_use,
        unit_price=Decimal(str(unit_price)),
    )
    db.add(substance)
    db.flush()
    return substance


def update_substance(db: Session, substance: Substance, changes: dict) -> Substance:
    if "quit_at" in changes and changes["quit_at"] is not None:
        if substance.relapse_count:
            raise ConflictError(
                "Daty rzucenia nie można zmienić po zarejestrowaniu wpadki",
                code="quit_date_locked",
            )
        substance.quit_at = changes["quit_at"]
        substance.abstinence_started_at = changes["quit_at"]
        substance.weeks_awarded = 0
    for field in ("name", "reason"):
        if changes.get(field) is not None:
            setattr(substance, field, changes[field].strip())
    if changes.get("daily_use") is not None:
        substance.daily_use = changes["daily_use"]
    if changes.get("unit_price") is not None:
        substance.unit_price = Decimal(str(changes["unit_price"]))
    db.flush()
    return substance


def award_week_bonuses(
    db: Session, user: User, substance: Substance, upto: datetime, now: datetime
) -> None:
    """+20 XP for every full week of the current abstinence not paid yet (up to `upto`)."""
    elapsed = int((upto - substance.abstinence_started_at).total_seconds())
    weeks = max(0, elapsed) // SECONDS_PER_WEEK
    start = substance.abstinence_started_at.isoformat()
    for week in range(substance.weeks_awarded + 1, weeks + 1):
        award_xp(
            db, user, XpSource.week_survived, now, ref=f"substance:{substance.id}:{start}:w{week}"
        )
    substance.weeks_awarded = max(substance.weeks_awarded, weeks)


def register_relapse(
    db: Session,
    user: User,
    substance: Substance,
    *,
    now: datetime,
    occurred_at: datetime | None,
    trigger: Trigger | None,
    reflection: str | None,
    craving_id: int | None,
    tracker: ActionTracker,
) -> Relapse:
    """Reset this substance's abstinence counter - and nothing else.

    The record, level, badges, savings and the general streak stay as they are.
    """
    at = occurred_at or now
    if at > now:
        raise DomainError(
            "Wpadka nie może być w przyszłości", code="relapse_in_future", status_code=422
        )
    if at < substance.abstinence_started_at:
        raise DomainError(
            "Wpadka musi wypaść po rozpoczęciu bieżącej abstynencji",
            code="relapse_before_abstinence",
            status_code=422,
        )

    craving = None
    if craving_id is not None:
        craving = get_owned(db, Craving, craving_id, user, "głód")
        if craving.substance_id != substance.id:
            raise DomainError("Głód dotyczy innej używki", code="craving_mismatch", status_code=422)
        if craving.status != CravingStatus.active:
            raise ConflictError("Ten głód jest już zamknięty", code="craving_closed")

    # Weeks completed before the slip still count for the XP bonus.
    award_week_bonuses(db, user, substance, at, now)

    seconds = current_abstinence_seconds(substance, at)
    relapse = Relapse(
        user_id=user.id,
        substance_id=substance.id,
        occurred_at=at,
        abstinence_started_at=substance.abstinence_started_at,
        abstinence_seconds=seconds,
        trigger=trigger,
        reflection=(reflection or "").strip() or None,
        craving_id=craving_id,
    )
    db.add(relapse)

    substance.prior_abstinence_seconds += seconds
    substance.best_abstinence_seconds = max(substance.best_abstinence_seconds, seconds)
    substance.abstinence_started_at = at
    substance.weeks_awarded = 0
    substance.relapse_count += 1

    if craving is not None:
        craving.status = CravingStatus.relapsed
        craving.resolved_at = now
    db.flush()

    if relapse.reflection:
        award_xp(db, user, XpSource.relapse_reflection, now, ref=f"relapse:{relapse.id}")
    return relapse


def set_reflection(
    db: Session, user: User, relapse: Relapse, reflection: str, now: datetime
) -> None:
    relapse.reflection = reflection.strip() or None
    if relapse.reflection:
        award_xp(db, user, XpSource.relapse_reflection, now, ref=f"relapse:{relapse.id}")


def list_relapses(db: Session, user: User, substance_id: int | None = None) -> list[Relapse]:
    query = select(Relapse).where(Relapse.user_id == user.id)
    if substance_id is not None:
        query = query.where(Relapse.substance_id == substance_id)
    return list(db.scalars(query.order_by(Relapse.occurred_at.desc(), Relapse.id.desc())))

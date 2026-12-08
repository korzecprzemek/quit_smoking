from datetime import datetime

from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.models.craving import Craving
from app.models.enums import CravingStatus, Trigger, XpSource
from app.models.mission import MissionDefinition
from app.models.substance import Substance
from app.models.user import User
from app.services import missions
from app.services.common import get_owned
from app.services.ledger import award_xp


def start_craving(
    db: Session,
    user: User,
    substance: Substance,
    *,
    intensity: int,
    trigger: Trigger | None,
    trigger_note: str | None,
    now: datetime,
) -> tuple[Craving, MissionDefinition | None]:
    """SOS button: log the craving and pick an exercise to do right now."""
    exercise = missions.pick_sos_exercise(db)
    craving = Craving(
        user_id=user.id,
        substance_id=substance.id,
        intensity=intensity,
        trigger=trigger,
        trigger_note=(trigger_note or "").strip() or None,
        exercise_id=exercise.id if exercise else None,
        started_at=now,
    )
    db.add(craving)
    db.flush()
    return craving, exercise


def mark_survived(
    db: Session, user: User, craving_id: int, note: str | None, now: datetime
) -> Craving:
    craving = get_owned(db, Craving, craving_id, user, "głód")
    if craving.status != CravingStatus.active:
        raise ConflictError("Ten głód jest już zamknięty", code="craving_closed")
    craving.status = CravingStatus.survived
    craving.resolved_at = now
    if note is not None:
        craving.note = note.strip() or None
    craving.xp_awarded = award_xp(db, user, XpSource.craving_survived, now)
    missions.bump_metric(db, user, "cravings_survived", now)
    return craving

from datetime import date, timedelta

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.api.deps import AUTH_RESPONSES, NOT_FOUND, CurrentUser, DbSession, Now
from app.api.presenters import craving_out, mission_definition_out, reward_out
from app.models.craving import Craving
from app.models.enums import CravingStatus
from app.models.substance import Substance
from app.schemas.common import ErrorOut, Page
from app.schemas.craving import (
    CravingIn,
    CravingNoteUpdate,
    CravingOut,
    CravingStartOut,
    CravingSurviveIn,
    CravingSurviveResult,
)
from app.services import badges, cravings, stats
from app.services.common import get_owned
from app.services.progress import sync_user
from app.services.timeutil import local_midnight_utc
from app.services.tracker import ActionTracker

router = APIRouter(prefix="/cravings", tags=["SOS i dziennik głodów"], responses=AUTH_RESPONSES)


@router.post(
    "",
    response_model=CravingStartOut,
    status_code=201,
    summary="Przycisk SOS: start głodu",
    responses=NOT_FOUND,
)
def start_craving(body: CravingIn, user: CurrentUser, db: DbSession, now: Now):
    """Użytkownik ocenia siłę zachcianki (1-10) i wskazuje wyzwalacz.

    Odpowiedź zawiera **powód rzucenia** do wyświetlenia oraz **ćwiczenie** do wykonania.
    Gdy głód minie, zgłoś to przez `POST /cravings/{id}/survive` (+XP, wpis do dziennika);
    jeśli skończył się wpadką, użyj `POST /substances/{id}/relapses` z `craving_id`.
    """
    substance = get_owned(db, Substance, body.substance_id, user, "używka")
    craving, exercise = cravings.start_craving(
        db,
        user,
        substance,
        intensity=body.intensity,
        trigger=body.trigger,
        trigger_note=body.trigger_note,
        now=now,
    )
    db.commit()
    return CravingStartOut(
        craving=craving_out(db, craving),
        reason=substance.reason,
        abstinence_seconds=stats.current_abstinence_seconds(substance, now),
        exercise=mission_definition_out(exercise) if exercise else None,
    )


@router.post(
    "/{craving_id}/survive",
    response_model=CravingSurviveResult,
    summary="Głód przetrwany",
    responses={
        **NOT_FOUND,
        409: {"model": ErrorOut, "description": "Głód jest już zamknięty"},
    },
)
def survive_craving(
    craving_id: int, body: CravingSurviveIn, user: CurrentUser, db: DbSession, now: Now
):
    """+15 XP (do 5 razy dziennie), wpis w prywatnym dzienniku i postęp misji tygodniowej."""
    tracker = ActionTracker(user)
    sync_user(db, user, now, tracker)
    craving = cravings.mark_survived(db, user, craving_id, body.note, now)
    badges.evaluate_badges(db, user, now, tracker)
    db.commit()
    return CravingSurviveResult(
        craving=craving_out(db, craving), reward=reward_out(db, user, tracker, now)
    )


@router.get("", response_model=Page[CravingOut], summary="Dziennik głodów")
def list_cravings(
    user: CurrentUser,
    db: DbSession,
    status: CravingStatus | None = None,
    substance_id: int | None = None,
    from_date: date | None = Query(None, description="Od dnia (w strefie użytkownika), włącznie"),
    to_date: date | None = Query(None, description="Do dnia (w strefie użytkownika), włącznie"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """Prywatny dziennik: widzi go wyłącznie właściciel. Od najnowszych."""
    query = select(Craving).where(Craving.user_id == user.id)
    if status:
        query = query.where(Craving.status == status)
    if substance_id:
        query = query.where(Craving.substance_id == substance_id)
    if from_date:
        query = query.where(Craving.started_at >= local_midnight_utc(user, from_date))
    if to_date:
        query = query.where(
            Craving.started_at < local_midnight_utc(user, to_date + timedelta(days=1))
        )
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(
        query.order_by(Craving.started_at.desc(), Craving.id.desc()).limit(limit).offset(offset)
    )
    return Page(items=[craving_out(db, c) for c in rows], total=total, limit=limit, offset=offset)


@router.get(
    "/{craving_id}", response_model=CravingOut, summary="Wpis w dzienniku", responses=NOT_FOUND
)
def get_craving(craving_id: int, user: CurrentUser, db: DbSession):
    return craving_out(db, get_owned(db, Craving, craving_id, user, "głód"))


@router.patch(
    "/{craving_id}",
    response_model=CravingOut,
    summary="Edycja notatki w dzienniku",
    responses=NOT_FOUND,
)
def update_craving_note(craving_id: int, body: CravingNoteUpdate, user: CurrentUser, db: DbSession):
    craving = get_owned(db, Craving, craving_id, user, "głód")
    craving.note = body.note.strip() or None
    db.commit()
    return craving_out(db, craving)

from fastapi import APIRouter, Response

from app.api.deps import AUTH_RESPONSES, NOT_FOUND, CurrentUser, DbSession, Now
from app.api.presenters import relapse_out, reward_out, substance_out
from app.models.substance import Relapse, Substance
from app.schemas.common import ErrorOut
from app.schemas.substance import (
    RelapseIn,
    RelapseOut,
    RelapseResult,
    RelapseUpdate,
    SubstanceCreate,
    SubstanceOut,
    SubstanceUpdate,
)
from app.services import stats, substances
from app.services.common import get_owned
from app.services.progress import sync_user
from app.services.tracker import ActionTracker

router = APIRouter(tags=["Używki"], responses=AUTH_RESPONSES)


@router.get("/substances", response_model=list[SubstanceOut], summary="Lista używek")
def list_substances(user: CurrentUser, db: DbSession, now: Now):
    """Używki użytkownika wraz z licznikami: timer abstynencji, rekord, pominięte dawki,
    zaoszczędzone pieniądze."""
    return [substance_out(s, now) for s in stats.load_substances(db, user.id)]


@router.post("/substances", response_model=SubstanceOut, status_code=201, summary="Dodanie używki")
def create_substance(body: SubstanceCreate, user: CurrentUser, db: DbSession, now: Now):
    substance = substances.create_substance(db, user, **body.model_dump())
    sync_user(db, user, now)
    db.commit()
    return substance_out(substance, now)


@router.get(
    "/substances/{substance_id}",
    response_model=SubstanceOut,
    summary="Szczegóły używki",
    responses=NOT_FOUND,
)
def get_substance(substance_id: int, user: CurrentUser, db: DbSession, now: Now):
    return substance_out(get_owned(db, Substance, substance_id, user, "używka"), now)


@router.patch(
    "/substances/{substance_id}",
    response_model=SubstanceOut,
    summary="Edycja używki",
    responses={
        **NOT_FOUND,
        409: {"model": ErrorOut, "description": "Daty rzucenia nie można zmienić po wpadce"},
    },
)
def update_substance(
    substance_id: int, body: SubstanceUpdate, user: CurrentUser, db: DbSession, now: Now
):
    substance = get_owned(db, Substance, substance_id, user, "używka")
    substances.update_substance(db, substance, body.model_dump(exclude_unset=True))
    db.commit()
    return substance_out(substance, now)


@router.delete(
    "/substances/{substance_id}",
    status_code=204,
    summary="Usunięcie używki",
    responses=NOT_FOUND,
)
def delete_substance(substance_id: int, user: CurrentUser, db: DbSession):
    """Usuwa używkę razem z jej wpadkami i odznakami czasowymi. Głody w dzienniku zostają."""
    db.delete(get_owned(db, Substance, substance_id, user, "używka"))
    db.commit()
    return Response(status_code=204)


@router.post(
    "/substances/{substance_id}/relapses",
    response_model=RelapseResult,
    status_code=201,
    summary="Rejestracja wpadki",
    responses={
        **NOT_FOUND,
        409: {"model": ErrorOut, "description": "Powiązany głód jest już zamknięty"},
        422: {"model": ErrorOut, "description": "Nieprawidłowy moment wpadki"},
    },
)
def register_relapse(
    substance_id: int, body: RelapseIn, user: CurrentUser, db: DbSession, now: Now
):
    """Wpadka zeruje **wyłącznie licznik abstynencji tej używki**.

    Rekord, poziom, XP, odznaki, zaoszczędzone pieniądze i ogólna passa pozostają bez zmian.
    Krótka refleksja (`reflection`) jest nagradzana XP.
    """
    tracker = ActionTracker(user)
    substance = get_owned(db, Substance, substance_id, user, "używka")
    relapse = substances.register_relapse(
        db,
        user,
        substance,
        now=now,
        occurred_at=body.occurred_at,
        trigger=body.trigger,
        reflection=body.reflection,
        craving_id=body.craving_id,
        tracker=tracker,
    )
    sync_user(db, user, now, tracker)
    db.commit()
    return RelapseResult(
        relapse=relapse_out(relapse),
        substance=substance_out(substance, now),
        reward=reward_out(db, user, tracker, now),
    )


@router.get(
    "/substances/{substance_id}/relapses",
    response_model=list[RelapseOut],
    summary="Historia wpadek używki",
    responses=NOT_FOUND,
)
def list_relapses(substance_id: int, user: CurrentUser, db: DbSession):
    get_owned(db, Substance, substance_id, user, "używka")
    return [relapse_out(r) for r in substances.list_relapses(db, user, substance_id)]


@router.patch(
    "/relapses/{relapse_id}",
    response_model=RelapseResult,
    summary="Dodanie lub zmiana refleksji po wpadce",
    responses=NOT_FOUND,
)
def update_reflection(
    relapse_id: int, body: RelapseUpdate, user: CurrentUser, db: DbSession, now: Now
):
    """Refleksję można dopisać później. XP za refleksję przyznawane jest tylko raz na wpadkę."""
    tracker = ActionTracker(user)
    relapse = get_owned(db, Relapse, relapse_id, user, "wpadka")
    substances.set_reflection(db, user, relapse, body.reflection, now)
    db.commit()
    substance = db.get(Substance, relapse.substance_id)
    return RelapseResult(
        relapse=relapse_out(relapse),
        substance=substance_out(substance, now),
        reward=reward_out(db, user, tracker, now),
    )

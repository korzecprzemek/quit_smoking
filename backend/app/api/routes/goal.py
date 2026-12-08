from fastapi import APIRouter, Response

from app.api.deps import AUTH_RESPONSES, NOT_FOUND, CurrentUser, DbSession, Now
from app.api.presenters import goal_out
from app.core.errors import NotFoundError
from app.schemas.goal import GoalIn, GoalOut
from app.services import goals
from app.services.progress import sync_user

router = APIRouter(prefix="/goal", tags=["Cel oszczędnościowy"], responses=AUTH_RESPONSES)


@router.get("", response_model=GoalOut, summary="Aktualny cel oszczędnościowy", responses=NOT_FOUND)
def get_goal(user: CurrentUser, db: DbSession, now: Now):
    """Zwraca ostatnio ustawiony cel (także osiągnięty) wraz z postępem do paska."""
    sync_user(db, user, now)
    db.commit()
    goal = goals.current_goal(db, user)
    if goal is None:
        raise NotFoundError("Nie ustawiono celu oszczędnościowego")
    return goal_out(db, user, goal, now)


@router.put("", response_model=GoalOut, summary="Ustawienie lub zmiana celu")
def put_goal(body: GoalIn, user: CurrentUser, db: DbSession, now: Now):
    """Zmienia trwający cel albo zakłada nowy (gdy poprzedni został osiągnięty).

    Postęp liczy się od momentu założenia celu: zaoszczędzone wcześniej pieniądze go nie zasilają.
    """
    goal = goals.upsert_goal(db, user, body.name, body.target_amount, now)
    sync_user(db, user, now)
    db.commit()
    return goal_out(db, user, goal, now)


@router.delete("", status_code=204, summary="Usunięcie celu", responses=NOT_FOUND)
def delete_goal(user: CurrentUser, db: DbSession):
    goal = goals.current_goal(db, user)
    if goal is None:
        raise NotFoundError("Nie ustawiono celu oszczędnościowego")
    db.delete(goal)
    db.commit()
    return Response(status_code=204)

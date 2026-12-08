from fastapi import APIRouter

from app.api.deps import AUTH_RESPONSES, CurrentUser, DbSession, Now
from app.api.presenters import user_out
from app.core.errors import ConflictError
from app.schemas.common import ErrorOut
from app.schemas.onboarding import OnboardingIn, OnboardingOut
from app.services import goals, substances
from app.services.progress import sync_user

router = APIRouter(prefix="/onboarding", tags=["Onboarding"], responses=AUTH_RESPONSES)


@router.post(
    "",
    response_model=OnboardingOut,
    status_code=201,
    summary="Konfiguracja początkowa",
    responses={409: {"model": ErrorOut, "description": "Onboarding został już wykonany"}},
)
def complete_onboarding(body: OnboardingIn, user: CurrentUser, db: DbSession, now: Now):
    """Jednym zapytaniem zapisuje wybrane używki (data rzucenia, dzienne zużycie, cena, powód),
    godzinę powiadomień, strefę czasową i opcjonalny cel oszczędnościowy.

    Kolejne używki lub zmiany robi się przez `/substances`, `/goal` i `PATCH /users/me`.
    """
    if user.onboarding_completed_at is not None:
        raise ConflictError("Onboarding został już wykonany", code="onboarding_done")

    user.timezone = body.timezone
    user.notification_time = body.notification_time
    if body.display_name:
        user.display_name = body.display_name.strip()

    created = [
        substances.create_substance(
            db,
            user,
            type=s.type,
            name=s.name,
            quit_at=s.quit_at,
            daily_use=s.daily_use,
            unit_price=s.unit_price,
            reason=s.reason,
        )
        for s in body.substances
    ]
    if body.savings_goal:
        goals.upsert_goal(db, user, body.savings_goal.name, body.savings_goal.target_amount, now)

    user.onboarding_completed_at = now
    sync_user(db, user, now)
    db.commit()
    return OnboardingOut(user=user_out(user), substance_ids=[s.id for s in created])

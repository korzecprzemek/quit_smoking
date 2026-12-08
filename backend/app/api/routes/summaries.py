from datetime import date

from fastapi import APIRouter, Query

from app.api.deps import AUTH_RESPONSES, CurrentUser, DbSession, Now
from app.schemas.common import ErrorOut
from app.schemas.summary import WeeklySummaryOut
from app.services import summaries

router = APIRouter(prefix="/summaries", tags=["Podsumowania"], responses=AUTH_RESPONSES)


@router.get(
    "/weekly",
    response_model=WeeklySummaryOut,
    summary="Podsumowanie tygodnia",
    responses={422: {"model": ErrorOut, "description": "week_start nie jest poniedziałkiem"}},
)
def weekly_summary(
    user: CurrentUser,
    db: DbSession,
    now: Now,
    week_start: date | None = Query(
        None,
        description="Poniedziałek wybranego tygodnia. Domyślnie ostatni zakończony tydzień.",
        examples=["2026-11-16"],
    ),
):
    """Przetrwane głody, zaoszczędzone pieniądze, najczęstszy wyzwalacz i inne liczby z tygodnia
    (poniedziałek-niedziela w strefie użytkownika) wraz z porównaniem do tygodnia wcześniejszego.
    Policzone na bieżąco z danych źródłowych."""
    return summaries.weekly_summary(db, user, week_start, now)

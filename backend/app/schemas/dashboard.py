from datetime import date, datetime

from pydantic import BaseModel, Field

from app.schemas.gamification import BadgeEarnedOut, LevelOut, StreakStatusOut
from app.schemas.goal import GoalOut
from app.schemas.substance import SubstanceOut


class TodayOut(BaseModel):
    date: date
    declared: bool = Field(description="Czy złożono dziś deklarację")
    missions_completed: int
    missions_total: int


class TotalsOut(BaseModel):
    money_saved: float
    doses_avoided: int
    cravings_survived: int
    relapses: int


class DashboardOut(BaseModel):
    """Wszystko, czego potrzebuje ekran główny, w jednym zapytaniu."""

    now: datetime = Field(description="Czas serwera - do synchronizacji timerów na żywo")
    display_name: str | None
    level: LevelOut
    tokens: int
    streak: StreakStatusOut
    substances: list[SubstanceOut]
    totals: TotalsOut
    goal: GoalOut | None
    today: TodayOut
    recent_badges: list[BadgeEarnedOut]

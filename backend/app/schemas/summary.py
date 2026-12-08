from datetime import date

from pydantic import BaseModel, Field

from app.models.enums import Trigger


class WeekMetrics(BaseModel):
    week_start: date = Field(description="Poniedziałek")
    week_end: date = Field(description="Niedziela")
    cravings_survived: int = Field(description="Przetrwane głody")
    cravings_total: int
    relapses: int
    money_saved: float = Field(description="Zaoszczędzone w tym tygodniu (zł)")
    doses_avoided: int
    missions_completed: int
    declarations: int
    xp_gained: int
    top_trigger: Trigger | None = Field(description="Najczęstszy wyzwalacz")
    top_trigger_count: int


class WeekChange(BaseModel):
    """Różnica względem poprzedniego tygodnia (dodatnia = więcej niż tydzień wcześniej)."""

    cravings_survived: int
    cravings_total: int
    relapses: int
    money_saved: float
    doses_avoided: int
    missions_completed: int
    declarations: int
    xp_gained: int


class WeeklySummaryOut(BaseModel):
    is_complete: bool = Field(description="False dla tygodnia, który jeszcze trwa")
    current: WeekMetrics
    previous: WeekMetrics
    change: WeekChange

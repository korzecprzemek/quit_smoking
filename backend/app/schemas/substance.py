from datetime import datetime

from pydantic import AwareDatetime, BaseModel, Field

from app.models.enums import SubstanceType, Trigger
from app.schemas.gamification import RewardOut


class SubstanceCreate(BaseModel):
    type: SubstanceType = Field(description="Rodzaj używki")
    name: str | None = Field(
        default=None,
        max_length=80,
        description="Własna nazwa (np. 'Marlboro'). Domyślnie nazwa wynikająca z typu.",
    )
    quit_at: AwareDatetime = Field(
        description="Data i godzina rzucenia ze strefą czasową (ISO 8601). Może być w przyszłości."
    )
    daily_use: float = Field(gt=0, le=1000, description="Dzienne zużycie przed rzuceniem (dawki)")
    unit_price: float = Field(
        ge=0,
        le=100000,
        description="Cena JEDNEJ dawki w zł (np. cena paczki / liczba papierosów w paczce)",
    )
    reason: str = Field(min_length=1, max_length=500, description="Powód rzucenia")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "type": "cigarettes",
                    "name": "Papierosy",
                    "quit_at": "2026-11-24T08:00:00+01:00",
                    "daily_use": 15,
                    "unit_price": 1.25,
                    "reason": "Chcę biegać bez zadyszki",
                }
            ]
        }
    }


class SubstanceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    quit_at: AwareDatetime | None = Field(
        default=None, description="Tylko dopóki nie zarejestrowano wpadki"
    )
    daily_use: float | None = Field(default=None, gt=0, le=1000)
    unit_price: float | None = Field(default=None, ge=0, le=100000)
    reason: str | None = Field(default=None, min_length=1, max_length=500)


class SubstanceStatsOut(BaseModel):
    abstinence_started_at: datetime = Field(
        description="Początek bieżącej abstynencji - od tego momentu liczy się timer na żywo"
    )
    abstinence_seconds: int = Field(
        description="Długość bieżącej abstynencji (0 przed datą rzucenia)"
    )
    record_seconds: int = Field(description="Rekord najdłuższej abstynencji; wpadka go nie zeruje")
    total_abstinent_seconds: int = Field(description="Suma wszystkich okresów abstynencji")
    doses_avoided: int = Field(description="Pominięte dawki (np. niezapalone papierosy)")
    money_saved: float = Field(description="Zaoszczędzone pieniądze (zł)")
    weeks_survived: int = Field(description="Pełne tygodnie bieżącej abstynencji")
    relapse_count: int


class SubstanceOut(BaseModel):
    id: int
    type: SubstanceType
    name: str
    reason: str
    quit_at: datetime
    daily_use: float
    unit_price: float
    created_at: datetime
    stats: SubstanceStatsOut


class RelapseIn(BaseModel):
    occurred_at: AwareDatetime | None = Field(
        default=None,
        description="Kiedy to się stało; domyślnie teraz (nie może być w przyszłości)",
    )
    trigger: Trigger | None = None
    reflection: str | None = Field(
        default=None,
        max_length=1000,
        description="Krótka refleksja - nagradzana XP (+5, raz dziennie)",
    )
    craving_id: int | None = Field(
        default=None, description="Aktywny głód (SOS), który zakończył się wpadką"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"trigger": "stress", "reflection": "Ciężki dzień w pracy, sięgnąłem z nawyku."}
            ]
        }
    }


class RelapseUpdate(BaseModel):
    reflection: str = Field(max_length=1000)


class RelapseOut(BaseModel):
    id: int
    substance_id: int
    occurred_at: datetime
    abstinence_seconds: int = Field(description="Ile trwała abstynencja zakończona tą wpadką")
    trigger: Trigger | None
    reflection: str | None
    craving_id: int | None
    created_at: datetime


class RelapseResult(BaseModel):
    relapse: RelapseOut
    substance: SubstanceOut = Field(description="Używka po wyzerowaniu licznika")
    reward: RewardOut

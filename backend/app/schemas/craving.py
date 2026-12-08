from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import CravingStatus, Trigger
from app.schemas.gamification import RewardOut
from app.schemas.mission import MissionDefinitionOut


class CravingIn(BaseModel):
    substance_id: int = Field(description="Używka, na którą jest głód")
    intensity: int = Field(
        ge=1, le=10, description="Siła zachcianki: 1 (słaba) - 10 (nie do zniesienia)"
    )
    trigger: Trigger | None = Field(default=None, description="Wyzwalacz")
    trigger_note: str | None = Field(
        default=None, max_length=200, description="Własny opis wyzwalacza"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [{"substance_id": 1, "intensity": 8, "trigger": "stress"}]
        }
    }


class CravingOut(BaseModel):
    id: int
    substance_id: int | None
    intensity: int
    trigger: Trigger | None
    trigger_note: str | None
    status: CravingStatus
    exercise: MissionDefinitionOut | None = Field(description="Ćwiczenie podpowiedziane przez SOS")
    note: str | None = Field(description="Prywatna notatka w dzienniku")
    xp_awarded: int
    started_at: datetime
    resolved_at: datetime | None


class CravingStartOut(BaseModel):
    craving: CravingOut
    reason: str = Field(description="Powód rzucenia użytkownika - do wyświetlenia na ekranie SOS")
    abstinence_seconds: int = Field(description="Ile już trwa abstynencja (motywacja)")
    exercise: MissionDefinitionOut | None


class CravingSurviveIn(BaseModel):
    note: str | None = Field(
        default=None, max_length=2000, description="Prywatna notatka do dziennika"
    )


class CravingNoteUpdate(BaseModel):
    note: str = Field(max_length=2000)


class CravingSurviveResult(BaseModel):
    craving: CravingOut
    reward: RewardOut

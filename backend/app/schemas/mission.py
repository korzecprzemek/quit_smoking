from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.enums import MissionKind, MissionStatus
from app.schemas.gamification import RewardOut


class MissionDefinitionOut(BaseModel):
    id: int
    code: str
    kind: MissionKind
    category: str = Field(examples=["breathing", "movement", "mindfulness"])
    title: str
    description: str
    duration_minutes: int | None
    xp_reward: int
    token_reward: int


class UserMissionOut(BaseModel):
    id: int
    kind: MissionKind
    status: MissionStatus
    progress: int = Field(description="Postęp (misje tygodniowe liczą się automatycznie)")
    target: int
    period_key: str = Field(description="Dzień (dzienne) lub poniedziałek tygodnia (tygodniowe)")
    xp_awarded: int
    tokens_awarded: int
    completed_at: datetime | None
    mission: MissionDefinitionOut


class DailyMissionsOut(BaseModel):
    date: date
    items: list[UserMissionOut]
    completed_count: int
    total_count: int


class WeeklyMissionsOut(BaseModel):
    week_start: date
    items: list[UserMissionOut]


class MissionCompleteResult(BaseModel):
    mission: UserMissionOut
    reward: RewardOut

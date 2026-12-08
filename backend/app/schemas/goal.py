from datetime import datetime

from pydantic import BaseModel, Field


class GoalIn(BaseModel):
    name: str = Field(min_length=1, max_length=120, description="Na co oszczędzasz")
    target_amount: float = Field(gt=0, le=10_000_000, description="Kwota celu (zł)")

    model_config = {
        "json_schema_extra": {"examples": [{"name": "Słuchawki", "target_amount": 400}]}
    }


class GoalOut(BaseModel):
    id: int
    name: str
    target_amount: float
    saved_amount: float = Field(description="Odłożone od ustawienia celu (zł)")
    remaining_amount: float
    progress_percent: float = Field(description="0-100, do paska postępu")
    achieved: bool
    achieved_at: datetime | None
    created_at: datetime

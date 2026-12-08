from datetime import time

from pydantic import BaseModel, Field, field_validator

from app.schemas.goal import GoalIn
from app.schemas.substance import SubstanceCreate
from app.schemas.user import UserOut, check_timezone


class OnboardingIn(BaseModel):
    substances: list[SubstanceCreate] = Field(
        min_length=1, max_length=10, description="Wybrane używki z konfiguracją początkową"
    )
    notification_time: time | None = Field(default=None, examples=["20:00"])
    timezone: str = Field(default="Europe/Warsaw", examples=["Europe/Warsaw"])
    display_name: str | None = Field(default=None, max_length=80)
    savings_goal: GoalIn | None = Field(default=None, description="Opcjonalny cel oszczędnościowy")

    _tz = field_validator("timezone")(check_timezone)

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "substances": [
                        {
                            "type": "cigarettes",
                            "quit_at": "2026-11-24T08:00:00+01:00",
                            "daily_use": 15,
                            "unit_price": 1.25,
                            "reason": "Zdrowie i kondycja",
                        }
                    ],
                    "notification_time": "20:00",
                    "timezone": "Europe/Warsaw",
                    "savings_goal": {"name": "Słuchawki", "target_amount": 400},
                }
            ]
        }
    }


class OnboardingOut(BaseModel):
    user: UserOut
    substance_ids: list[int]

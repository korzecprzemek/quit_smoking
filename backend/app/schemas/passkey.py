import json
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


class PasskeyName(BaseModel):
    name: str = Field(min_length=1, max_length=80)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        if not value.strip():
            raise ValueError("Podaj nazwę klucza")
        return value.strip()


class RegistrationStart(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)


class CeremonyResponse(BaseModel):
    challenge_id: str = Field(min_length=1, max_length=64)
    credential: dict[str, Any]

    @field_validator("credential")
    @classmethod
    def limit_credential(cls, value):
        if len(json.dumps(value)) > 32768:
            raise ValueError("Odpowiedź passkey jest zbyt duża")
        return value


class RegistrationFinish(CeremonyResponse, PasskeyName):
    pass


class CeremonyOptions(BaseModel):
    challenge_id: str
    public_key: dict[str, Any]


class PasskeyOut(PasskeyName):
    id: int
    created_at: datetime
    last_used_at: datetime | None

    model_config = {"from_attributes": True}

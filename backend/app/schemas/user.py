from datetime import datetime, time

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.services.timeutil import is_valid_timezone


def check_timezone(value: str | None) -> str | None:
    if value is not None and not is_valid_timezone(value):
        raise ValueError("Nieznana strefa czasowa (oczekiwano nazwy IANA, np. Europe/Warsaw)")
    return value


class UserOut(BaseModel):
    is_admin: bool
    id: int
    email: EmailStr
    display_name: str | None
    timezone: str = Field(description="Strefa IANA; wyznacza początek 'dnia' dla passy i misji")
    notification_time: time | None = Field(description="Godzina powiadomień (HH:MM)")
    onboarding_completed: bool = Field(description="Czy użytkownik przeszedł onboarding")
    created_at: datetime


class UserUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)
    timezone: str | None = Field(default=None, examples=["Europe/Warsaw"])
    notification_time: time | None = Field(default=None, examples=["20:00"])

    _tz = field_validator("timezone")(check_timezone)


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

from datetime import date, datetime

from pydantic import BaseModel


class AdminOverview(BaseModel):
    users: int
    onboarded: int
    administrators: int
    substances: int
    cravings_survived: int


class AdminUserOut(BaseModel):
    id: int
    email: str
    display_name: str | None
    is_admin: bool
    onboarding_completed: bool
    created_at: datetime
    xp: int
    level: int
    streak_current: int
    streak_best: int
    last_streak_activity: date | None


class AdminUsersOut(BaseModel):
    items: list[AdminUserOut]
    total: int
    limit: int
    offset: int


class AdminSubstanceOut(BaseModel):
    id: int
    type: str
    abstinence_days: int
    best_days: int
    money_saved: float
    relapses: int


class AdminUserDetail(AdminUserOut):
    timezone: str
    tokens: int
    badges: int
    completed_missions: int
    cravings_survived: int
    money_saved: float
    substances: list[AdminSubstanceOut]

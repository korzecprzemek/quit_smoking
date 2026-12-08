from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models.enums import BadgeCategory, StreakEventKind, XpSource


class LevelOut(BaseModel):
    level: int
    xp: int = Field(description="Łączna liczba punktów XP")
    level_start_xp: int = Field(description="XP, od którego zaczyna się obecny poziom")
    next_level_xp: int = Field(description="XP potrzebne do kolejnego poziomu")
    xp_into_level: int
    xp_to_next: int


class StreakEventOut(BaseModel):
    kind: StreakEventKind
    day: date
    value: int | None
    created_at: datetime


class RepairOut(BaseModel):
    available: bool = Field(description="Czy utraconą passę można jeszcze naprawić")
    lost_streak: int | None = Field(description="Długość utraconej passy")
    deadline: datetime | None = Field(description="Do kiedy można naprawić (24 h od utraty)")
    missions_completed_today: int
    missions_required: int = Field(description="Ile misji dnia trzeba wykonać ('podwójna misja')")


class StreakStatusOut(BaseModel):
    current: int = Field(description="Bieżąca passa (dni)")
    best: int = Field(description="Najdłuższa passa")
    active_today: bool = Field(description="Czy dziś już zaliczono dzień")
    last_active_on: date | None
    freezes: int = Field(description="Posiadane zamrożenia passy")
    max_freezes: int
    freeze_price_tokens: int
    repair: RepairOut
    recent_events: list[StreakEventOut]


class BadgeEarnedOut(BaseModel):
    code: str
    name: str
    description: str
    category: BadgeCategory
    substance_id: int | None
    token_reward: int
    earned_at: datetime


class BadgeStatusOut(BaseModel):
    code: str
    category: BadgeCategory
    name: str
    description: str
    threshold: float = Field(
        description="Próg: sekundy (czas), zł (oszczędności), dni (passa) lub liczba (głody)"
    )
    token_reward: int
    substance_id: int | None = Field(
        description="Dla odznak czasowych: używka, której dotyczą (po jednej odznace na używkę)"
    )
    earned: bool
    earned_at: datetime | None
    current_value: float = Field(description="Aktualna wartość do porównania z progiem")


class RewardOut(BaseModel):
    """Co użytkownik zyskał dzięki tej akcji."""

    xp_awarded: int = Field(description="0, jeśli osiągnięto dzienny limit XP dla tej aktywności")
    tokens_awarded: int
    level: LevelOut
    leveled_up: bool
    new_badges: list[BadgeEarnedOut]
    streak: StreakStatusOut


class XpRuleOut(BaseModel):
    source: XpSource
    description: str
    amount: int
    daily_limit: int | None


class ProgressOut(BaseModel):
    level: LevelOut
    tokens: int
    xp_rules: list[XpRuleOut]


class XpEventOut(BaseModel):
    id: int
    source: XpSource
    amount: int
    day: date
    created_at: datetime


class TokenTransactionOut(BaseModel):
    id: int
    amount: int = Field(description="Dodatnia: zdobyte, ujemna: wydane")
    reason: str
    created_at: datetime


class DeclarationOut(BaseModel):
    id: int
    day: date
    created_at: datetime


class DeclarationResult(BaseModel):
    declaration: DeclarationOut
    reward: RewardOut


class DeclarationStatusOut(BaseModel):
    day: date
    declared: bool

"""Every tunable number of the gamification system, in one place."""

from dataclasses import dataclass

from app.models.enums import XpSource

SECONDS_PER_DAY = 24 * 60 * 60
SECONDS_PER_WEEK = 7 * SECONDS_PER_DAY


@dataclass(frozen=True)
class XpRule:
    amount: int
    daily_limit: int | None  # max awards per local day; None = unlimited
    description: str


XP_RULES: dict[XpSource, XpRule] = {
    XpSource.declaration: XpRule(5, 1, "Codzienna deklaracja"),
    XpSource.mission: XpRule(10, 3, "Wykonanie misji dnia"),
    XpSource.craving_survived: XpRule(15, 5, "Przetrwany głód (SOS)"),
    XpSource.week_survived: XpRule(20, None, "Tydzień abstynencji bez wpadki"),
    XpSource.relapse_reflection: XpRule(5, 1, "Refleksja po wpadce"),
}

DAILY_MISSIONS_PER_DAY = 3

# Streak
FREEZE_PRICE_TOKENS = 30
MAX_FREEZES = 2
REPAIR_MISSIONS_REQUIRED = 2  # "double mission of the day"

# Level n starts at XP_LEVEL_STEP * n * (n - 1): 0, 100, 300, 600, 1000, ...
XP_LEVEL_STEP = 50

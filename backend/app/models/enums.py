"""Allowed values for string columns.

The database stores plain strings (no native enum types), so adding a value
never needs a migration; validation happens in the Pydantic schemas.
"""

from enum import StrEnum


class SubstanceType(StrEnum):
    cigarettes = "cigarettes"
    vape = "vape"
    snus = "snus"
    alcohol = "alcohol"
    other = "other"


class Trigger(StrEnum):
    stress = "stress"
    boredom = "boredom"
    social = "social"
    alcohol = "alcohol"
    coffee = "coffee"
    after_meal = "after_meal"
    emotions = "emotions"
    work_break = "work_break"
    habit = "habit"
    other = "other"


class CravingStatus(StrEnum):
    active = "active"
    survived = "survived"
    relapsed = "relapsed"


class MissionKind(StrEnum):
    daily = "daily"
    weekly = "weekly"
    sos = "sos"  # exercises suggested by the SOS button


class MissionStatus(StrEnum):
    assigned = "assigned"
    completed = "completed"


class XpSource(StrEnum):
    declaration = "declaration"
    mission = "mission"
    craving_survived = "craving_survived"
    week_survived = "week_survived"
    relapse_reflection = "relapse_reflection"


class BadgeCategory(StrEnum):
    abstinence = "abstinence"
    savings = "savings"
    streak = "streak"
    cravings = "cravings"


class StreakEventKind(StrEnum):
    freeze_bought = "freeze_bought"
    freeze_used = "freeze_used"
    broken = "broken"
    repaired = "repaired"

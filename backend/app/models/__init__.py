# Importing every model registers it on Base.metadata (needed by Alembic and tests).
from app.models.craving import Craving
from app.models.gamification import (
    DailyDeclaration,
    StreakEvent,
    TokenTransaction,
    UserBadge,
    XpEvent,
)
from app.models.goal import SavingsGoal
from app.models.mission import MissionDefinition, UserMission
from app.models.passkey import Passkey, PasskeyChallenge
from app.models.substance import Relapse, Substance
from app.models.user import User

__all__ = [
    "Passkey",
    "PasskeyChallenge",
    "Craving",
    "DailyDeclaration",
    "MissionDefinition",
    "Relapse",
    "SavingsGoal",
    "StreakEvent",
    "Substance",
    "TokenTransaction",
    "User",
    "UserBadge",
    "UserMission",
    "XpEvent",
]

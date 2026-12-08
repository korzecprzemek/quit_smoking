"""Badge catalogue and automatic awarding. Earning a badge pays tokens (a "milestone")."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.craving import Craving
from app.models.enums import BadgeCategory, CravingStatus
from app.models.gamification import UserBadge
from app.models.goal import SavingsGoal
from app.models.substance import Substance
from app.models.user import User
from app.services import stats
from app.services.ledger import grant_tokens
from app.services.rules import SECONDS_PER_DAY
from app.services.tracker import ActionTracker


@dataclass(frozen=True)
class BadgeDef:
    code: str
    category: BadgeCategory
    name: str
    description: str
    threshold: float  # seconds / PLN / days / count, depending on the category
    token_reward: int


def _abstinence(code, days, name, tokens):
    return BadgeDef(
        f"abstinence_{code}",
        BadgeCategory.abstinence,
        name,
        f"{name} bez używki",
        days * SECONDS_PER_DAY,
        tokens,
    )


BADGES: list[BadgeDef] = [
    # Time without the substance (one badge per substance).
    _abstinence("1d", 1, "Doba", 5),
    _abstinence("3d", 3, "3 dni", 10),
    _abstinence("7d", 7, "Tydzień", 15),
    _abstinence("30d", 30, "Miesiąc", 30),
    _abstinence("90d", 90, "3 miesiące", 50),
    _abstinence("180d", 180, "Pół roku", 80),
    _abstinence("365d", 365, "Rok", 150),
    # Money saved (all substances together).
    *[
        BadgeDef(f"savings_{n}", BadgeCategory.savings, f"{n} zł", f"Zaoszczędzone {n} zł", n, t)
        for n, t in [(50, 5), (100, 5), (250, 10), (500, 15), (1000, 25), (2500, 40), (5000, 75)]
    ],
    BadgeDef(
        "savings_goal",
        BadgeCategory.savings,
        "Cel osiągnięty",
        "Uzbierano kwotę na cel oszczędnościowy",
        1,
        50,
    ),
    # Streak (best streak ever, so a lost streak does not take the badge away).
    *[
        BadgeDef(f"streak_{n}", BadgeCategory.streak, f"Passa {n} dni", f"Passa {n} dni", n, t)
        for n, t in [(7, 10), (30, 30), (100, 60), (365, 120)]
    ],
    # Cravings survived.
    *[
        BadgeDef(
            f"cravings_{n}",
            BadgeCategory.cravings,
            "Pierwszy pokonany głód" if n == 1 else f"{n} pokonanych głodów",
            f"Pokonane głody: {n}",
            n,
            t,
        )
        for n, t in [(1, 5), (10, 10), (50, 20), (100, 40)]
    ],
]
BADGES_BY_CODE = {b.code: b for b in BADGES}


def scope_key(substance_id: int | None) -> str:
    return "global" if substance_id is None else f"substance:{substance_id}"


def survived_cravings_count(db: Session, user: User) -> int:
    return db.scalar(
        select(func.count())
        .select_from(Craving)
        .where(Craving.user_id == user.id, Craving.status == CravingStatus.survived)
    )


def badge_progress(
    db: Session, user: User, substances: list[Substance], now: datetime
) -> dict[str, float]:
    """Current value per category: what the thresholds are compared against."""
    totals = stats.user_totals(substances, now)
    goal = db.scalar(
        select(SavingsGoal).where(SavingsGoal.user_id == user.id).order_by(SavingsGoal.id.desc())
    )
    return {
        BadgeCategory.savings: totals.money_saved,
        BadgeCategory.streak: user.streak_best,
        BadgeCategory.cravings: survived_cravings_count(db, user),
        "goal": 1 if goal is not None and goal.achieved_at is not None else 0,
    }


def evaluate_badges(
    db: Session, user: User, now: datetime, tracker: ActionTracker | None = None
) -> list[UserBadge]:
    """Award every badge whose threshold is reached. Returns the newly earned ones."""
    substances = stats.load_substances(db, user.id)
    progress = badge_progress(db, user, substances, now)
    owned = {
        (b.code, b.scope_key)
        for b in db.scalars(select(UserBadge).where(UserBadge.user_id == user.id))
    }

    earned: list[UserBadge] = []

    def award(badge: BadgeDef, substance_id: int | None = None) -> None:
        key = (badge.code, scope_key(substance_id))
        if key in owned:
            return
        row = UserBadge(
            user_id=user.id,
            code=badge.code,
            scope_key=key[1],
            substance_id=substance_id,
            earned_at=now,
        )
        db.add(row)
        owned.add(key)
        earned.append(row)
        grant_tokens(db, user, badge.token_reward, "badge", ref=f"{badge.code}:{key[1]}")

    for badge in BADGES:
        if badge.category == BadgeCategory.abstinence:
            for s in substances:
                if stats.record_seconds(s, now) >= badge.threshold:
                    award(badge, s.id)
        elif badge.code == "savings_goal":
            if progress["goal"] >= badge.threshold:
                award(badge)
        elif progress[badge.category] >= badge.threshold:
            award(badge)

    db.flush()
    if tracker is not None:
        tracker.new_badges.extend(earned)
    return earned

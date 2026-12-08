from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.goal import SavingsGoal
from app.models.user import User
from app.services import stats


def current_goal(db: Session, user: User) -> SavingsGoal | None:
    return db.scalar(
        select(SavingsGoal).where(SavingsGoal.user_id == user.id).order_by(SavingsGoal.id.desc())
    )


def total_saved(db: Session, user: User, now: datetime) -> float:
    return stats.user_totals(stats.load_substances(db, user.id), now).money_saved


def saved_towards(goal: SavingsGoal, total: float) -> float:
    return round(max(0.0, total - float(goal.baseline_saved)), 2)


def upsert_goal(db: Session, user: User, name: str, target: float, now: datetime) -> SavingsGoal:
    """Change the open goal, or start a new one if there is none / the last one is achieved."""
    goal = current_goal(db, user)
    if goal is None or goal.achieved_at is not None:
        goal = SavingsGoal(
            user_id=user.id,
            baseline_saved=Decimal(str(total_saved(db, user, now))),
        )
        db.add(goal)
    goal.name = name
    goal.target_amount = Decimal(str(target))
    db.flush()
    sync_goal(db, user, now)
    return goal


def sync_goal(db: Session, user: User, now: datetime) -> None:
    goal = current_goal(db, user)
    if goal is None or goal.achieved_at is not None:
        return
    if saved_towards(goal, total_saved(db, user, now)) >= float(goal.target_amount):
        goal.achieved_at = now

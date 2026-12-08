"""`sync_user`: bring the lazily-evaluated parts of a user's state up to date."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.user import User
from app.services import badges, goals, missions, stats, streak
from app.services.substances import award_week_bonuses
from app.services.tracker import ActionTracker


def sync_user(db: Session, user: User, now: datetime, tracker: ActionTracker | None = None) -> None:
    """Run everything that depends on the passage of time.

    There is no scheduler: streaks, weekly XP bonuses, today's missions, the savings
    goal and badges are all brought up to date here, on every request that reads or
    changes progress. It is idempotent.
    """
    streak.sync_streak(db, user, now)
    for substance in stats.load_substances(db, user.id):
        award_week_bonuses(db, user, substance, now, now)
    missions.ensure_daily_missions(db, user, now)
    missions.ensure_weekly_missions(db, user, now)
    goals.sync_goal(db, user, now)
    badges.evaluate_badges(db, user, now, tracker)

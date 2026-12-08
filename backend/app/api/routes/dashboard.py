from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import AUTH_RESPONSES, CurrentUser, DbSession, Now
from app.api.presenters import (
    badge_earned_out,
    goal_out,
    level_out,
    streak_status,
    substance_out,
)
from app.models.enums import MissionStatus
from app.models.gamification import DailyDeclaration, UserBadge
from app.schemas.dashboard import DashboardOut, TodayOut, TotalsOut
from app.services import badges, goals, missions, stats
from app.services.progress import sync_user
from app.services.timeutil import local_day

router = APIRouter(prefix="/dashboard", tags=["Ekran główny"], responses=AUTH_RESPONSES)


@router.get("", response_model=DashboardOut, summary="Dane ekranu głównego")
def get_dashboard(user: CurrentUser, db: DbSession, now: Now):
    """Timery na żywo (`stats.abstinence_started_at` + `now`), oszczędności, pominięte dawki,
    cel oszczędnościowy, passa, poziom, żetony i status dnia - w jednej odpowiedzi.

    Zapytanie przy okazji aktualizuje stan zależny od czasu (passa, misje dnia, odznaki)."""
    sync_user(db, user, now)
    db.commit()

    substances = stats.load_substances(db, user.id)
    totals = stats.user_totals(substances, now)
    goal = goals.current_goal(db, user)
    today = local_day(user, now)
    daily = missions.ensure_daily_missions(db, user, now)
    recent = db.scalars(
        select(UserBadge)
        .where(UserBadge.user_id == user.id)
        .order_by(UserBadge.earned_at.desc(), UserBadge.id.desc())
        .limit(5)
    )

    return DashboardOut(
        now=now,
        display_name=user.display_name,
        level=level_out(user.xp),
        tokens=user.tokens,
        streak=streak_status(db, user, now),
        substances=[substance_out(s, now) for s in substances],
        totals=TotalsOut(
            money_saved=totals.money_saved,
            doses_avoided=totals.doses_avoided,
            cravings_survived=badges.survived_cravings_count(db, user),
            relapses=sum(s.relapse_count for s in substances),
        ),
        goal=goal_out(db, user, goal, now) if goal else None,
        today=TodayOut(
            date=today,
            declared=db.scalar(
                select(DailyDeclaration.id).where(
                    DailyDeclaration.user_id == user.id, DailyDeclaration.day == today
                )
            )
            is not None,
            missions_completed=sum(um.status == MissionStatus.completed for um, _ in daily),
            missions_total=len(daily),
        ),
        recent_badges=[badge_earned_out(b) for b in recent],
    )

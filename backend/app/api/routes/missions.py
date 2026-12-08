from fastapi import APIRouter

from app.api.deps import AUTH_RESPONSES, NOT_FOUND, CurrentUser, DbSession, Now
from app.api.presenters import reward_out, user_mission_out
from app.models.enums import MissionStatus
from app.schemas.common import ErrorOut
from app.schemas.mission import DailyMissionsOut, MissionCompleteResult, WeeklyMissionsOut
from app.services import badges, missions
from app.services.progress import sync_user
from app.services.timeutil import local_day, monday_of
from app.services.tracker import ActionTracker

router = APIRouter(prefix="/missions", tags=["Misje"], responses=AUTH_RESPONSES)


@router.get("/today", response_model=DailyMissionsOut, summary="Dzień z aplikacją: misje na dziś")
def today_missions(user: CurrentUser, db: DbSession, now: Now):
    """Przy pierwszym zapytaniu w danym dniu losuje 3 misje z katalogu i zapisuje je użytkownikowi;
    kolejne zapytania zwracają te same. Wykonanie misji: +10 XP (limit 3 dziennie)."""
    sync_user(db, user, now)
    db.commit()
    rows = missions.ensure_daily_missions(db, user, now)
    return DailyMissionsOut(
        date=local_day(user, now),
        items=[user_mission_out(um, d) for um, d in rows],
        completed_count=sum(um.status == MissionStatus.completed for um, _ in rows),
        total_count=len(rows),
    )


@router.get(
    "/weekly", response_model=WeeklyMissionsOut, summary="Misje tygodniowe (nagroda: żetony)"
)
def weekly_missions(user: CurrentUser, db: DbSession, now: Now):
    """Postęp liczy się sam (np. przetrwane głody, wykonane misje). Po osiągnięciu celu
    misja kończy się automatycznie i wypłaca żetony."""
    sync_user(db, user, now)
    db.commit()
    rows = missions.ensure_weekly_missions(db, user, now)
    return WeeklyMissionsOut(
        week_start=monday_of(local_day(user, now)),
        items=[user_mission_out(um, d) for um, d in rows],
    )


@router.post(
    "/{mission_id}/complete",
    response_model=MissionCompleteResult,
    summary="Wykonanie misji dnia",
    responses={
        **NOT_FOUND,
        409: {
            "model": ErrorOut,
            "description": "Misja wykonana, z innego dnia albo nie do ręcznego zaliczenia",
        },
    },
)
def complete_mission(mission_id: int, user: CurrentUser, db: DbSession, now: Now):
    """Zalicza misję dnia: XP, dzień do passy, postęp misji tygodniowych, a przy utraconej
    passie - postęp naprawy (po 2 misjach tego samego dnia passa wraca)."""
    tracker = ActionTracker(user)
    sync_user(db, user, now, tracker)
    um, definition = missions.complete_daily_mission(db, user, mission_id, now, tracker)
    badges.evaluate_badges(db, user, now, tracker)
    db.commit()
    return MissionCompleteResult(
        mission=user_mission_out(um, definition), reward=reward_out(db, user, tracker, now)
    )

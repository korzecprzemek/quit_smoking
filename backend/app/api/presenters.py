"""ORM objects -> response schemas."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.craving import Craving
from app.models.gamification import StreakEvent, UserBadge
from app.models.goal import SavingsGoal
from app.models.mission import MissionDefinition, UserMission
from app.models.substance import Relapse, Substance
from app.models.user import User
from app.schemas.craving import CravingOut
from app.schemas.gamification import (
    BadgeEarnedOut,
    LevelOut,
    RepairOut,
    RewardOut,
    StreakEventOut,
    StreakStatusOut,
)
from app.schemas.goal import GoalOut
from app.schemas.mission import MissionDefinitionOut, UserMissionOut
from app.schemas.substance import RelapseOut, SubstanceOut, SubstanceStatsOut
from app.schemas.user import UserOut
from app.services import badges, goals, stats, streak
from app.services.ledger import level_info
from app.services.rules import FREEZE_PRICE_TOKENS, MAX_FREEZES, REPAIR_MISSIONS_REQUIRED
from app.services.timeutil import local_day
from app.services.tracker import ActionTracker


def user_out(user: User) -> UserOut:
    return UserOut(
        is_admin=user.is_admin,
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        timezone=user.timezone,
        notification_time=user.notification_time,
        onboarding_completed=user.onboarding_completed_at is not None,
        created_at=user.created_at,
    )


def level_out(xp: int) -> LevelOut:
    return LevelOut(**level_info(xp).__dict__)


def substance_out(substance: Substance, now: datetime) -> SubstanceOut:
    s = stats.substance_stats(substance, now)
    return SubstanceOut(
        id=substance.id,
        type=substance.type,
        name=substance.name,
        reason=substance.reason,
        quit_at=substance.quit_at,
        daily_use=substance.daily_use,
        unit_price=float(substance.unit_price),
        created_at=substance.created_at,
        stats=SubstanceStatsOut(
            abstinence_started_at=substance.abstinence_started_at,
            abstinence_seconds=s.abstinence_seconds,
            record_seconds=s.record_seconds,
            total_abstinent_seconds=s.total_abstinent_seconds,
            doses_avoided=s.doses_avoided,
            money_saved=s.money_saved,
            weeks_survived=s.weeks_survived,
            relapse_count=substance.relapse_count,
        ),
    )


def relapse_out(relapse: Relapse) -> RelapseOut:
    return RelapseOut(
        id=relapse.id,
        substance_id=relapse.substance_id,
        occurred_at=relapse.occurred_at,
        abstinence_seconds=relapse.abstinence_seconds,
        trigger=relapse.trigger,
        reflection=relapse.reflection,
        craving_id=relapse.craving_id,
        created_at=relapse.created_at,
    )


def goal_out(db: Session, user: User, goal: SavingsGoal, now: datetime) -> GoalOut:
    target = float(goal.target_amount)
    saved = goals.saved_towards(goal, goals.total_saved(db, user, now))
    return GoalOut(
        id=goal.id,
        name=goal.name,
        target_amount=target,
        saved_amount=min(saved, target) if goal.achieved_at else saved,
        remaining_amount=round(max(0.0, target - saved), 2),
        progress_percent=round(min(100.0, saved / target * 100), 1),
        achieved=goal.achieved_at is not None,
        achieved_at=goal.achieved_at,
        created_at=goal.created_at,
    )


def mission_definition_out(d: MissionDefinition) -> MissionDefinitionOut:
    return MissionDefinitionOut.model_validate(d, from_attributes=True)


def user_mission_out(um: UserMission, d: MissionDefinition) -> UserMissionOut:
    return UserMissionOut(
        id=um.id,
        kind=um.kind,
        status=um.status,
        progress=um.progress,
        target=um.target,
        period_key=um.period_key,
        xp_awarded=um.xp_awarded,
        tokens_awarded=um.tokens_awarded,
        completed_at=um.completed_at,
        mission=mission_definition_out(d),
    )


def craving_out(db: Session, craving: Craving) -> CravingOut:
    exercise = db.get(MissionDefinition, craving.exercise_id) if craving.exercise_id else None
    return CravingOut(
        id=craving.id,
        substance_id=craving.substance_id,
        intensity=craving.intensity,
        trigger=craving.trigger,
        trigger_note=craving.trigger_note,
        status=craving.status,
        exercise=mission_definition_out(exercise) if exercise else None,
        note=craving.note,
        xp_awarded=craving.xp_awarded,
        started_at=craving.started_at,
        resolved_at=craving.resolved_at,
    )


def streak_event_out(e: StreakEvent) -> StreakEventOut:
    return StreakEventOut(kind=e.kind, day=e.day, value=e.value, created_at=e.created_at)


def streak_status(db: Session, user: User, now: datetime) -> StreakStatusOut:
    available = streak.repair_available(user, now)
    return StreakStatusOut(
        current=user.streak_current,
        best=user.streak_best,
        active_today=user.streak_last_active_on == local_day(user, now),
        last_active_on=user.streak_last_active_on,
        freezes=user.streak_freezes,
        max_freezes=MAX_FREEZES,
        freeze_price_tokens=FREEZE_PRICE_TOKENS,
        repair=RepairOut(
            available=available,
            lost_streak=user.streak_repair_value if available else None,
            deadline=user.streak_repair_deadline if available else None,
            missions_completed_today=streak.completed_daily_missions_today(db, user, now),
            missions_required=REPAIR_MISSIONS_REQUIRED,
        ),
        recent_events=[streak_event_out(e) for e in streak.recent_events(db, user, 5)],
    )


def badge_earned_out(b: UserBadge) -> BadgeEarnedOut:
    d = badges.BADGES_BY_CODE[b.code]
    return BadgeEarnedOut(
        code=b.code,
        name=d.name,
        description=d.description,
        category=d.category,
        substance_id=b.substance_id,
        token_reward=d.token_reward,
        earned_at=b.earned_at,
    )


def reward_out(db: Session, user: User, tracker: ActionTracker, now: datetime) -> RewardOut:
    return RewardOut(
        xp_awarded=tracker.xp_gained(user),
        tokens_awarded=max(0, tracker.tokens_gained(user)),
        level=level_out(user.xp),
        leveled_up=tracker.leveled_up(user),
        new_badges=[badge_earned_out(b) for b in tracker.new_badges],
        streak=streak_status(db, user, now),
    )

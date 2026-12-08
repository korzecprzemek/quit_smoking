"""Read-only summaries. Never expose journal text, reasons or password hashes."""

from typing import Literal

from fastapi import APIRouter, Query
from sqlalchemy import func, or_, select

from app.api.deps import AUTH_RESPONSES, AdminUser, DbSession, Now
from app.core.errors import NotFoundError
from app.models.craving import Craving
from app.models.gamification import UserBadge
from app.models.mission import UserMission
from app.models.substance import Substance
from app.models.user import User
from app.schemas.admin import (
    AdminOverview,
    AdminSubstanceOut,
    AdminUserDetail,
    AdminUserOut,
    AdminUsersOut,
)
from app.services import stats
from app.services.ledger import level_for_xp
from app.services.timeutil import local_day

router = APIRouter(
    prefix="/admin",
    tags=["Administracja"],
    responses={
        **AUTH_RESPONSES,
        403: {"description": "Wymagane konto administratora"},
    },
)


def user_summary(user, now):
    # Project the current streak without spending freezes or awarding XP on a read.
    missed = (
        (local_day(user, now) - user.streak_last_active_on).days - 1
        if user.streak_last_active_on
        else 0
    )
    return AdminUserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        is_admin=user.is_admin,
        onboarding_completed=user.onboarding_completed_at is not None,
        created_at=user.created_at,
        xp=user.xp,
        level=level_for_xp(user.xp),
        streak_current=0 if missed > user.streak_freezes else user.streak_current,
        streak_best=user.streak_best,
        last_streak_activity=user.streak_last_active_on,
    )


@router.get("/overview", response_model=AdminOverview)
def overview(admin: AdminUser, db: DbSession):
    def count(model, *conditions):
        return db.scalar(select(func.count()).select_from(model).where(*conditions))

    return AdminOverview(
        users=count(User),
        onboarded=count(User, User.onboarding_completed_at.is_not(None)),
        administrators=count(User, User.is_admin.is_(True)),
        substances=count(Substance),
        cravings_survived=count(Craving, Craving.status == "survived"),
    )


@router.get("/users", response_model=AdminUsersOut)
def users(
    admin: AdminUser,
    db: DbSession,
    now: Now,
    q: str = Query(default="", max_length=100),
    status: Literal["all", "onboarded", "pending", "admin"] = "all",
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    query = select(User)
    if q.strip():
        term = q.strip().lower()
        query = query.where(
            or_(
                func.lower(User.email).contains(term, autoescape=True),
                func.lower(User.display_name).contains(term, autoescape=True),
            )
        )
    if status == "onboarded":
        query = query.where(User.onboarding_completed_at.is_not(None))
    elif status == "pending":
        query = query.where(User.onboarding_completed_at.is_(None))
    elif status == "admin":
        query = query.where(User.is_admin.is_(True))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(
        query.order_by(User.created_at.desc(), User.id.desc()).offset(offset).limit(limit)
    )
    return AdminUsersOut(
        items=[user_summary(u, now) for u in rows], total=total, limit=limit, offset=offset
    )


@router.get("/users/{user_id}", response_model=AdminUserDetail)
def user_detail(user_id: int, admin: AdminUser, db: DbSession, now: Now):
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("Nie znaleziono użytkownika")
    substances = stats.load_substances(db, user.id)

    def count(model, *conditions):
        return db.scalar(
            select(func.count()).select_from(model).where(model.user_id == user.id, *conditions)
        )

    return AdminUserDetail(
        **user_summary(user, now).model_dump(),
        timezone=user.timezone,
        tokens=user.tokens,
        badges=count(UserBadge),
        completed_missions=count(UserMission, UserMission.status == "completed"),
        cravings_survived=count(Craving, Craving.status == "survived"),
        money_saved=stats.user_totals(substances, now).money_saved,
        substances=[
            AdminSubstanceOut(
                id=s.id,
                type=s.type,
                abstinence_days=stats.current_abstinence_seconds(s, now) // 86400,
                best_days=stats.record_seconds(s, now) // 86400,
                money_saved=stats.substance_stats(s, now).money_saved,
                relapses=s.relapse_count,
            )
            for s in substances
        ],
    )

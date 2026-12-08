from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.api.deps import AUTH_RESPONSES, CurrentUser, DbSession, Now
from app.api.presenters import level_out, reward_out, streak_status
from app.core.errors import ConflictError
from app.models.enums import BadgeCategory, XpSource
from app.models.gamification import DailyDeclaration, TokenTransaction, UserBadge, XpEvent
from app.schemas.common import ErrorOut, Page
from app.schemas.gamification import (
    BadgeStatusOut,
    DeclarationOut,
    DeclarationResult,
    DeclarationStatusOut,
    ProgressOut,
    StreakStatusOut,
    TokenTransactionOut,
    XpEventOut,
    XpRuleOut,
)
from app.services import badges, missions, stats, streak
from app.services.ledger import award_xp
from app.services.progress import sync_user
from app.services.rules import XP_RULES
from app.services.timeutil import local_day
from app.services.tracker import ActionTracker

router = APIRouter(tags=["Grywalizacja"], responses=AUTH_RESPONSES)


@router.post(
    "/declarations",
    response_model=DeclarationResult,
    status_code=201,
    summary="Codzienna deklaracja",
    responses={409: {"model": ErrorOut, "description": "Dzisiejsza deklaracja już złożona"}},
)
def declare_today(user: CurrentUser, db: DbSession, now: Now):
    """„Dziś nie sięgam po używkę”. Daje +5 XP i zalicza dzień do passy. Raz dziennie."""
    tracker = ActionTracker(user)
    sync_user(db, user, now, tracker)
    today = local_day(user, now)
    if db.scalar(
        select(DailyDeclaration.id).where(
            DailyDeclaration.user_id == user.id, DailyDeclaration.day == today
        )
    ):
        raise ConflictError("Deklaracja na dziś została już złożona", code="already_declared")

    declaration = DailyDeclaration(user_id=user.id, day=today)
    db.add(declaration)
    db.flush()
    award_xp(db, user, XpSource.declaration, now)
    streak.record_activity(db, user, now)
    missions.bump_metric(db, user, "declarations", now)
    badges.evaluate_badges(db, user, now, tracker)
    db.commit()
    return DeclarationResult(
        declaration=DeclarationOut(
            id=declaration.id, day=declaration.day, created_at=declaration.created_at
        ),
        reward=reward_out(db, user, tracker, now),
    )


@router.get(
    "/declarations/today",
    response_model=DeclarationStatusOut,
    summary="Czy dziś złożono deklarację",
)
def declaration_status(user: CurrentUser, db: DbSession, now: Now):
    today = local_day(user, now)
    declared = db.scalar(
        select(DailyDeclaration.id).where(
            DailyDeclaration.user_id == user.id, DailyDeclaration.day == today
        )
    )
    return DeclarationStatusOut(day=today, declared=declared is not None)


@router.get("/streak", response_model=StreakStatusOut, summary="Passa (seria)")
def get_streak(user: CurrentUser, db: DbSession, now: Now):
    """Bieżąca i najlepsza passa, zamrożenia oraz możliwość naprawy utraconej passy.

    Dzień zalicza się po złożeniu deklaracji lub wykonaniu misji dnia. Wpadka passy nie przerywa.
    """
    sync_user(db, user, now)
    db.commit()
    return streak_status(db, user, now)


@router.post(
    "/streak/freezes",
    response_model=StreakStatusOut,
    status_code=201,
    summary="Zakup zamrożenia passy za żetony",
    responses={
        409: {
            "model": ErrorOut,
            "description": "Za mało żetonów (`insufficient_tokens`) "
            "lub osiągnięto limit (`freeze_limit_reached`)",
        }
    },
)
def buy_freeze(user: CurrentUser, db: DbSession, now: Now):
    """Zamrożenie chroni passę, gdy zapomnisz o aktywności: zużywa się automatycznie
    za każdy pominięty dzień (bez fizycznej wpadki)."""
    sync_user(db, user, now)
    streak.buy_freeze(db, user, now)
    db.commit()
    return streak_status(db, user, now)


@router.get("/progress", response_model=ProgressOut, summary="Poziom, XP i żetony")
def get_progress(user: CurrentUser, db: DbSession, now: Now):
    """Poziom i XP oraz tabela zasad przyznawania XP (kwoty i dzienne limity)."""
    sync_user(db, user, now)
    db.commit()
    return ProgressOut(
        level=level_out(user.xp),
        tokens=user.tokens,
        xp_rules=[
            XpRuleOut(
                source=source, description=r.description, amount=r.amount, daily_limit=r.daily_limit
            )
            for source, r in XP_RULES.items()
        ],
    )


@router.get("/progress/xp-events", response_model=Page[XpEventOut], summary="Historia XP")
def xp_history(
    user: CurrentUser,
    db: DbSession,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    query = select(XpEvent).where(XpEvent.user_id == user.id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(XpEvent.id.desc()).limit(limit).offset(offset))
    return Page(
        items=[
            XpEventOut(
                id=e.id, source=e.source, amount=e.amount, day=e.day, created_at=e.created_at
            )
            for e in rows
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/progress/token-transactions",
    response_model=Page[TokenTransactionOut],
    summary="Historia żetonów",
)
def token_history(
    user: CurrentUser,
    db: DbSession,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    query = select(TokenTransaction).where(TokenTransaction.user_id == user.id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(TokenTransaction.id.desc()).limit(limit).offset(offset))
    return Page(
        items=[
            TokenTransactionOut(id=t.id, amount=t.amount, reason=t.reason, created_at=t.created_at)
            for t in rows
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/badges", response_model=list[BadgeStatusOut], summary="Odznaki: katalog i zdobyte")
def list_badges(user: CurrentUser, db: DbSession, now: Now):
    """Pełny katalog odznak ze statusem. Odznaki czasowe są osobne dla każdej używki.
    Odznaki przyznawane są automatycznie; ich zdobycie wypłaca żetony."""
    sync_user(db, user, now)
    db.commit()
    substances = stats.load_substances(db, user.id)
    progress = badges.badge_progress(db, user, substances, now)
    owned = {
        (b.code, b.scope_key): b
        for b in db.scalars(select(UserBadge).where(UserBadge.user_id == user.id))
    }

    out: list[BadgeStatusOut] = []

    def entry(defn: badges.BadgeDef, substance_id: int | None, value: float) -> BadgeStatusOut:
        have = owned.get((defn.code, badges.scope_key(substance_id)))
        return BadgeStatusOut(
            code=defn.code,
            category=defn.category,
            name=defn.name,
            description=defn.description,
            threshold=defn.threshold,
            token_reward=defn.token_reward,
            substance_id=substance_id,
            earned=have is not None,
            earned_at=have.earned_at if have else None,
            current_value=value,
        )

    for defn in badges.BADGES:
        if defn.category == BadgeCategory.abstinence:
            out += [entry(defn, s.id, stats.record_seconds(s, now)) for s in substances]
        elif defn.code == "savings_goal":
            out.append(entry(defn, None, progress["goal"]))
        else:
            out.append(entry(defn, None, progress[defn.category]))
    return out

from app.models.gamification import UserBadge
from app.models.user import User
from app.services.ledger import level_for_xp


class ActionTracker:
    """Collects what one request earned, so the response can report it.

    Create it before touching the user, pass it to the services, then read the
    totals at the end.
    """

    def __init__(self, user: User):
        self._xp_before = user.xp
        self._tokens_before = user.tokens
        self.level_before = level_for_xp(user.xp)
        self.new_badges: list[UserBadge] = []

    def xp_gained(self, user: User) -> int:
        return user.xp - self._xp_before

    def tokens_gained(self, user: User) -> int:
        return user.tokens - self._tokens_before

    def leveled_up(self, user: User) -> bool:
        return level_for_xp(user.xp) > self.level_before

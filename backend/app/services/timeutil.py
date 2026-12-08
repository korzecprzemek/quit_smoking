from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.models.user import User


def is_valid_timezone(name: str) -> bool:
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        return False
    return True


def user_zone(user: User) -> ZoneInfo:
    try:
        return ZoneInfo(user.timezone)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        return ZoneInfo("UTC")


def local_day(user: User, now: datetime) -> date:
    """The user's calendar day for the instant `now`."""
    return now.astimezone(user_zone(user)).date()


def local_midnight_utc(user: User, day: date) -> datetime:
    """The instant (UTC) at which local `day` starts."""
    return datetime.combine(day, time.min, tzinfo=user_zone(user)).astimezone(UTC)


def monday_of(day: date) -> date:
    return day - timedelta(days=day.weekday())

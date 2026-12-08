from typing import TypeVar

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models.user import User

T = TypeVar("T")


def get_owned(db: Session, model: type[T], object_id: int, user: User, what: str) -> T:
    """Load `model` by id, but only if it belongs to `user`.

    Someone else's object gives the same 404 as a missing one, so ids cannot be probed.
    """
    obj = db.get(model, object_id)
    if obj is None or obj.user_id != user.id:
        raise NotFoundError(f"Nie znaleziono: {what}")
    return obj

from datetime import datetime
from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.clock import utcnow
from app.core.errors import AuthError, DomainError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import ErrorOut

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="auth/token",
    description="Token dostępowy z `POST /auth/login` lub `POST /auth/token`.",
)

DbSession = Annotated[Session, Depends(get_db)]


def get_now() -> datetime:
    """Current time. A dependency so tests can freeze or move the clock."""
    return utcnow()


Now = Annotated[datetime, Depends(get_now)]


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    user_id = decode_token(token, "access")
    user = db.get(User, user_id)
    if user is None:
        raise AuthError("Użytkownik nie istnieje", code="invalid_token")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]

# Documented on every authenticated router.
AUTH_RESPONSES = {401: {"model": ErrorOut, "description": "Brak lub nieprawidłowy token"}}
NOT_FOUND = {
    404: {"model": ErrorOut, "description": "Zasób nie istnieje lub należy do kogoś innego"}
}


def get_admin_user(user: CurrentUser) -> User:
    if not user.is_admin:
        raise DomainError("Dostęp tylko dla administratora", code="admin_required", status_code=403)
    return user


AdminUser = Annotated[User, Depends(get_admin_user)]

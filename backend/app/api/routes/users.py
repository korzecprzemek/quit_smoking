from fastapi import APIRouter, Response

from app.api.deps import AUTH_RESPONSES, CurrentUser, DbSession
from app.api.presenters import user_out
from app.core.errors import DomainError
from app.core.security import hash_password, verify_password
from app.schemas.user import PasswordChange, UserOut, UserUpdate

router = APIRouter(prefix="/users/me", tags=["Konto"], responses=AUTH_RESPONSES)


@router.get("", response_model=UserOut, summary="Moje konto")
def get_me(user: CurrentUser):
    return user_out(user)


@router.patch("", response_model=UserOut, summary="Zmiana ustawień konta")
def update_me(body: UserUpdate, user: CurrentUser, db: DbSession):
    """Zmienia nazwę, strefę czasową lub godzinę powiadomień (przesłane pola)."""
    for field in body.model_fields_set:
        value = getattr(body, field)
        if field == "timezone" and value is None:
            continue
        setattr(user, field, value)
    db.commit()
    return user_out(user)


@router.put("/password", status_code=204, summary="Zmiana hasła")
def change_password(body: PasswordChange, user: CurrentUser, db: DbSession):
    if not verify_password(body.current_password, user.password_hash):
        raise DomainError("Obecne hasło jest nieprawidłowe", code="wrong_password", status_code=400)
    user.password_hash = hash_password(body.new_password)
    db.commit()
    return Response(status_code=204)


@router.delete("", status_code=204, summary="Usunięcie konta wraz z wszystkimi danymi")
def delete_me(user: CurrentUser, db: DbSession):
    """Nieodwracalnie usuwa konto oraz wszystkie powiązane dane (używki, dziennik, XP...)."""
    db.delete(user)
    db.commit()
    return Response(status_code=204)

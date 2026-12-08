from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import DbSession
from app.api.presenters import user_out
from app.core.config import get_settings
from app.core.errors import AuthError, ConflictError
from app.core.security import create_token, decode_token, hash_password, verify_password
from app.models.user import User
from app.schemas.auth import LoginIn, RefreshIn, RegisterIn, TokenPair
from app.schemas.common import ErrorOut
from app.schemas.user import UserOut

router = APIRouter(prefix="/auth", tags=["Autoryzacja"])

_BAD_CREDENTIALS = "Nieprawidłowy e-mail lub hasło"


def _token_pair(user: User) -> TokenPair:
    return TokenPair(
        access_token=create_token(user.id, "access"),
        refresh_token=create_token(user.id, "refresh"),
        expires_in=get_settings().access_token_expire_minutes * 60,
    )


def _authenticate(db: DbSession, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    # Always verifies a hash (a dummy one for unknown e-mails): same timing, same message.
    if not verify_password(password, user.password_hash if user else None) or user is None:
        raise AuthError(_BAD_CREDENTIALS, code="invalid_credentials")
    return user


@router.post(
    "/register",
    response_model=UserOut,
    status_code=201,
    summary="Rejestracja konta",
    responses={409: {"model": ErrorOut, "description": "Adres e-mail jest już zajęty"}},
)
def register(body: RegisterIn, db: DbSession):
    """Tworzy konto (e-mail + hasło). Hasło jest przechowywane jako hash Argon2.

    Po rejestracji zaloguj się (`/auth/login`), a następnie wykonaj `POST /onboarding`.
    """
    email = body.email.strip().lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise ConflictError("Konto z tym adresem e-mail już istnieje", code="email_taken")
    user = User(
        email=email,
        password_hash=hash_password(body.password),
        display_name=(body.display_name or "").strip() or None,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:  # two simultaneous registrations
        db.rollback()
        raise ConflictError("Konto z tym adresem e-mail już istnieje", code="email_taken") from exc
    return user_out(user)


@router.post(
    "/login",
    response_model=TokenPair,
    summary="Logowanie (JSON)",
    responses={401: {"model": ErrorOut, "description": "Błędny e-mail lub hasło"}},
)
def login(body: LoginIn, db: DbSession):
    """Zwraca parę tokenów JWT: krótkotrwały `access_token` i `refresh_token`."""
    return _token_pair(_authenticate(db, body.email, body.password))


@router.post(
    "/token",
    response_model=TokenPair,
    summary="Logowanie (formularz OAuth2 dla przycisku Authorize)",
    responses={401: {"model": ErrorOut, "description": "Błędny e-mail lub hasło"}},
)
def login_form(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    """To samo co `/auth/login`, ale w formacie formularza OAuth2.

    Służy przyciskowi **Authorize** w Swaggerze: w polu `username` wpisz adres e-mail.
    """
    return _token_pair(_authenticate(db, form.username, form.password))


@router.post(
    "/refresh",
    response_model=TokenPair,
    summary="Odświeżenie tokenów",
    responses={
        401: {"model": ErrorOut, "description": "Token odświeżający wygasł lub jest błędny"}
    },
)
def refresh(body: RefreshIn, db: DbSession):
    user_id = decode_token(body.refresh_token, "refresh")
    user = db.get(User, user_id)
    if user is None:
        raise AuthError("Użytkownik nie istnieje", code="invalid_token")
    return _token_pair(user)

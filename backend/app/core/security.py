from datetime import datetime, timedelta
from typing import Literal

import jwt
from pwdlib import PasswordHash

from app.core.clock import utcnow
from app.core.config import get_settings
from app.core.errors import AuthError

TokenType = Literal["access", "refresh"]

_hasher = PasswordHash.recommended()  # Argon2id
# Verified against when the e-mail is unknown, so login timing does not reveal
# which addresses are registered.
_DUMMY_HASH = _hasher.hash("not-a-real-password")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    return _hasher.verify(password, password_hash or _DUMMY_HASH) and password_hash is not None


def create_token(user_id: int, token_type: TokenType, now: datetime | None = None) -> str:
    settings = get_settings()
    now = now or utcnow()
    lifetime = (
        timedelta(minutes=settings.access_token_expire_minutes)
        if token_type == "access"
        else timedelta(days=settings.refresh_token_expire_days)
    )
    payload = {"sub": str(user_id), "type": token_type, "iat": now, "exp": now + lifetime}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str, expected_type: TokenType) -> int:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        if payload.get("type") != expected_type:
            raise AuthError("Nieprawidłowy typ tokenu", code="invalid_token")
        return int(payload["sub"])
    except jwt.ExpiredSignatureError as exc:
        raise AuthError("Token wygasł", code="token_expired") from exc
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise AuthError("Nieprawidłowy token", code="invalid_token") from exc

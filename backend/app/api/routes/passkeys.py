"""WebAuthn ceremonies: server-generated, expiring, single-use challenges."""

import json
import secrets
from datetime import timedelta

from fastapi import APIRouter, Response
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    options_to_json,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import base64url_to_bytes
from webauthn.helpers.exceptions import WebAuthnException
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from app.api.deps import CurrentUser, DbSession, Now
from app.api.routes.auth import token_pair
from app.core.config import get_settings
from app.core.errors import AuthError, ConflictError, DomainError, NotFoundError
from app.core.security import verify_password
from app.models.passkey import Passkey, PasskeyChallenge
from app.models.user import User
from app.schemas.auth import TokenPair
from app.schemas.passkey import (
    CeremonyOptions,
    CeremonyResponse,
    PasskeyName,
    PasskeyOut,
    RegistrationFinish,
    RegistrationStart,
)

router = APIRouter(prefix="/auth/passkeys", tags=["Passkey"])
MAX_PASSKEYS = 10


def _options(db, now, options, purpose, user_id=None):
    db.execute(delete(PasskeyChallenge).where(PasskeyChallenge.expires_at <= now))
    challenge = PasskeyChallenge(
        id=secrets.token_urlsafe(32),
        challenge=options.challenge,
        purpose=purpose,
        user_id=user_id,
        expires_at=now + timedelta(minutes=5),
    )
    db.add(challenge)
    db.commit()
    return CeremonyOptions(
        challenge_id=challenge.id, public_key=json.loads(options_to_json(options))
    )


def _consume(db, now, challenge_id, purpose, user_id=None):
    # DELETE RETURNING is atomic even across workers. Commit before verification so
    # failed assertions cannot reuse the same challenge either.
    challenge = db.execute(
        delete(PasskeyChallenge)
        .where(
            PasskeyChallenge.id == challenge_id,
            PasskeyChallenge.purpose == purpose,
            PasskeyChallenge.user_id == user_id,
            PasskeyChallenge.expires_at > now,
        )
        .returning(PasskeyChallenge.challenge)
    ).scalar_one_or_none()
    db.commit()
    if challenge is None:
        raise DomainError(
            "Próba wygasła lub została już użyta. Spróbuj ponownie.",
            code="passkey_challenge_invalid",
        )
    return challenge


def _validate_client_context(credential):
    client_data = json.loads(base64url_to_bytes(credential["response"]["clientDataJSON"]))
    if client_data.get("crossOrigin", False) is not False:
        raise ValueError("Cross-origin frames are not supported")


def _owned(db, user, key_id):
    key = db.scalar(select(Passkey).where(Passkey.id == key_id, Passkey.user_id == user.id))
    if key is None:
        raise NotFoundError("Nie znaleziono klucza dostępu")
    return key


@router.get("", response_model=list[PasskeyOut], summary="Moje klucze dostępu")
def list_passkeys(user: CurrentUser, db: DbSession):
    return list(db.scalars(select(Passkey).where(Passkey.user_id == user.id).order_by(Passkey.id)))


@router.post("/register/options", response_model=CeremonyOptions)
def register_options(body: RegistrationStart, user: CurrentUser, db: DbSession, now: Now):
    if not verify_password(body.current_password, user.password_hash):
        raise DomainError("Obecne hasło jest nieprawidłowe", code="wrong_password")
    keys = list(db.scalars(select(Passkey).where(Passkey.user_id == user.id)))
    if len(keys) >= MAX_PASSKEYS:
        raise ConflictError("Możesz mieć maksymalnie 10 kluczy dostępu")
    if user.webauthn_user_handle is None:
        # A concurrent tab must reuse the same opaque handle for this account.
        db.execute(
            update(User)
            .where(User.id == user.id, User.webauthn_user_handle.is_(None))
            .values(webauthn_user_handle=secrets.token_hex(32))
        )
        db.flush()
        db.refresh(user)
    settings = get_settings()
    options = generate_registration_options(
        rp_id=settings.webauthn_rp_id,
        rp_name=settings.webauthn_rp_name,
        user_id=bytes.fromhex(user.webauthn_user_handle),
        user_name=user.email,
        user_display_name=user.display_name or user.email,
        authenticator_selection=AuthenticatorSelectionCriteria(
            resident_key=ResidentKeyRequirement.REQUIRED,
            user_verification=UserVerificationRequirement.REQUIRED,
        ),
        exclude_credentials=[PublicKeyCredentialDescriptor(id=k.credential_id) for k in keys],
    )
    return _options(db, now, options, "register", user.id)


@router.post("/register/verify", response_model=PasskeyOut, status_code=201)
def register_verify(body: RegistrationFinish, user: CurrentUser, db: DbSession, now: Now):
    challenge = _consume(db, now, body.challenge_id, "register", user.id)
    settings = get_settings()
    try:
        _validate_client_context(body.credential)
        verified = verify_registration_response(
            credential=body.credential,
            expected_challenge=challenge,
            expected_rp_id=settings.webauthn_rp_id,
            expected_origin=settings.webauthn_origins,
            require_user_verification=True,
        )
    except (WebAuthnException, ValueError, TypeError, KeyError, AttributeError) as exc:
        raise DomainError(
            "Nie udało się potwierdzić klucza. Spróbuj ponownie.", code="passkey_invalid"
        ) from exc
    # Serialize account-level registrations to enforce the limit in concurrent tabs.
    db.scalar(select(User).where(User.id == user.id).with_for_update())
    if (
        db.scalar(select(func.count()).select_from(Passkey).where(Passkey.user_id == user.id))
        >= MAX_PASSKEYS
    ):
        raise ConflictError("Możesz mieć maksymalnie 10 kluczy dostępu")
    key = Passkey(
        user_id=user.id,
        name=body.name,
        credential_id=verified.credential_id,
        public_key=verified.credential_public_key,
        sign_count=verified.sign_count,
        device_type=verified.credential_device_type.value,
        backed_up=verified.credential_backed_up,
        created_at=now,
    )
    db.add(key)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("Ten klucz dostępu jest już zapisany", code="passkey_exists") from exc
    return key


@router.post("/login/options", response_model=CeremonyOptions)
def login_options(db: DbSession, now: Now):
    options = generate_authentication_options(
        rp_id=get_settings().webauthn_rp_id,
        user_verification=UserVerificationRequirement.REQUIRED,
    )
    return _options(db, now, options, "login")


@router.post("/login/verify", response_model=TokenPair)
def login_verify(body: CeremonyResponse, db: DbSession, now: Now):
    challenge = _consume(db, now, body.challenge_id, "login")
    settings = get_settings()
    try:
        _validate_client_context(body.credential)
        credential_id = base64url_to_bytes(body.credential["id"])
        key = db.scalar(
            select(Passkey).where(Passkey.credential_id == credential_id).with_for_update()
        )
        if key is None:
            raise ValueError("Unknown key")
        verified = verify_authentication_response(
            credential=body.credential,
            expected_challenge=challenge,
            expected_rp_id=settings.webauthn_rp_id,
            expected_origin=settings.webauthn_origins,
            credential_public_key=key.public_key,
            credential_current_sign_count=key.sign_count,
            require_user_verification=True,
        )
        user = db.get(User, key.user_id)
        handle = body.credential["response"]["userHandle"]
        if (
            user is None
            or not user.webauthn_user_handle
            or not handle
            or not secrets.compare_digest(
                base64url_to_bytes(handle), bytes.fromhex(user.webauthn_user_handle)
            )
        ):
            raise ValueError("Wrong account handle")
    except (WebAuthnException, ValueError, TypeError, KeyError, AttributeError) as exc:
        raise AuthError(
            "Nie udało się zalogować tym kluczem. Spróbuj ponownie lub użyj hasła.",
            code="passkey_invalid",
        ) from exc
    key.sign_count = verified.new_sign_count
    key.device_type = verified.credential_device_type.value
    key.backed_up = verified.credential_backed_up
    key.last_used_at = now
    db.commit()
    return token_pair(user)


@router.patch("/{key_id}", response_model=PasskeyOut)
def rename_passkey(key_id: int, body: PasskeyName, user: CurrentUser, db: DbSession):
    key = _owned(db, user, key_id)
    key.name = body.name
    db.commit()
    return key


@router.delete("/{key_id}", status_code=204)
def delete_passkey(key_id: int, user: CurrentUser, db: DbSession):
    db.delete(_owned(db, user, key_id))
    db.commit()
    return Response(status_code=204)

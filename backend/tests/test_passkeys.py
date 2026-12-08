"""Exercise the real WebAuthn verifier using a software P-256 authenticator."""

import base64
import hashlib
import json
import secrets

import cbor2
import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from sqlalchemy import select

from app.models.passkey import Passkey, PasskeyChallenge
from tests.helpers import register_and_login


def b64(value):
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


class Authenticator:
    def __init__(self):
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.id = secrets.token_bytes(32)
        self.handle = None

    def registration(self, options, *, origin="http://localhost:5173", flags=0x45, rp="localhost"):
        self.handle = options["public_key"]["user"]["id"]
        public = self.key.public_key().public_numbers()
        cose = cbor2.dumps(
            {1: 2, 3: -7, -1: 1, -2: public.x.to_bytes(32, "big"), -3: public.y.to_bytes(32, "big")}
        )
        client = json.dumps(
            {
                "type": "webauthn.create",
                "challenge": options["public_key"]["challenge"],
                "origin": origin,
                "crossOrigin": False,
            }
        ).encode()
        auth = (
            hashlib.sha256(rp.encode()).digest()
            + bytes([flags])
            + bytes(4)
            + bytes(16)
            + len(self.id).to_bytes(2, "big")
            + self.id
            + cose
        )
        return {
            "id": b64(self.id),
            "rawId": b64(self.id),
            "type": "public-key",
            "response": {
                "clientDataJSON": b64(client),
                "attestationObject": b64(
                    cbor2.dumps({"fmt": "none", "authData": auth, "attStmt": {}})
                ),
            },
            "clientExtensionResults": {},
        }

    def assertion(
        self, options, *, origin="http://localhost:5173", flags=0x05, rp="localhost", count=1
    ):
        client = json.dumps(
            {
                "type": "webauthn.get",
                "challenge": options["public_key"]["challenge"],
                "origin": origin,
                "crossOrigin": False,
            }
        ).encode()
        auth = hashlib.sha256(rp.encode()).digest() + bytes([flags]) + count.to_bytes(4, "big")
        signature = self.key.sign(auth + hashlib.sha256(client).digest(), ec.ECDSA(hashes.SHA256()))
        return {
            "id": b64(self.id),
            "rawId": b64(self.id),
            "type": "public-key",
            "response": {
                "clientDataJSON": b64(client),
                "authenticatorData": b64(auth),
                "signature": b64(signature),
                "userHandle": self.handle,
            },
            "clientExtensionResults": {},
        }


def registration_options(client, headers):
    response = client.post(
        "/auth/passkeys/register/options",
        headers=headers,
        json={"current_password": "mocneHaslo123"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def enroll(client, headers, authenticator=None):
    authenticator = authenticator or Authenticator()
    options = registration_options(client, headers)
    response = client.post(
        "/auth/passkeys/register/verify",
        headers=headers,
        json={
            "challenge_id": options["challenge_id"],
            "credential": authenticator.registration(options),
            "name": "MacBook",
        },
    )
    assert response.status_code == 201, response.text
    return authenticator, response.json()


def login_options(client):
    return client.post("/auth/passkeys/login/options").json()


def verify_login(client, options, credential):
    return client.post(
        "/auth/passkeys/login/verify",
        json={"challenge_id": options["challenge_id"], "credential": credential},
    )


def test_full_passkey_lifecycle(client, auth):
    authenticator, key = enroll(client, auth)
    assert key["name"] == "MacBook"
    assert key["last_used_at"] is None
    listing = client.get("/auth/passkeys", headers=auth)
    assert len(listing.json()) == 1
    assert "public_key" not in listing.text
    options = login_options(client)
    response = verify_login(client, options, authenticator.assertion(options))
    assert response.status_code == 200, response.text
    tokens = response.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    assert client.get("/users/me", headers=headers).json()["email"] == "anna@example.com"
    assert (
        client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code
        == 200
    )
    assert client.get("/auth/passkeys", headers=headers).json()[0]["last_used_at"] is not None
    assert (
        client.patch(
            f"/auth/passkeys/{key['id']}", headers=headers, json={"name": "Telefon"}
        ).json()["name"]
        == "Telefon"
    )
    assert client.delete(f"/auth/passkeys/{key['id']}", headers=headers).status_code == 204
    options = login_options(client)
    assert (
        verify_login(client, options, authenticator.assertion(options, count=2)).status_code == 401
    )
    assert (
        client.post(
            "/auth/login", json={"email": "anna@example.com", "password": "mocneHaslo123"}
        ).status_code
        == 200
    )


@pytest.mark.parametrize(
    "kwargs", [{"origin": "https://evil.example"}, {"rp": "evil.example"}, {"flags": 0x41}]
)
def test_registration_verifies_origin_rp_and_user_verification(client, auth, kwargs):
    options = registration_options(client, auth)
    credential = Authenticator().registration(options, **kwargs)
    result = client.post(
        "/auth/passkeys/register/verify",
        headers=auth,
        json={"challenge_id": options["challenge_id"], "credential": credential, "name": "Bad"},
    )
    assert result.status_code == 400
    assert client.get("/auth/passkeys", headers=auth).json() == []


@pytest.mark.parametrize(
    "kwargs", [{"origin": "https://evil.example"}, {"rp": "evil.example"}, {"flags": 0x01}]
)
def test_login_verifies_origin_rp_and_user_verification(client, auth, kwargs):
    authenticator, _ = enroll(client, auth)
    options = login_options(client)
    assert (
        verify_login(client, options, authenticator.assertion(options, **kwargs)).status_code == 401
    )
    assert verify_login(client, options, authenticator.assertion(options)).status_code == 400


def test_wrong_signature_and_user_handle(client, auth):
    authenticator, _ = enroll(client, auth)
    options = login_options(client)
    credential = authenticator.assertion(options)
    credential["response"]["signature"] = b64(b"invalid signature")
    assert verify_login(client, options, credential).status_code == 401
    options = login_options(client)
    credential = authenticator.assertion(options)
    credential["response"]["userHandle"] = b64(b"another user")
    assert verify_login(client, options, credential).status_code == 401


def test_challenge_single_use_expiry_and_counter(client, auth, clock):
    authenticator, _ = enroll(client, auth)
    options = login_options(client)
    credential = authenticator.assertion(options)
    assert verify_login(client, options, credential).status_code == 200
    assert verify_login(client, options, credential).status_code == 400
    new_options = login_options(client)
    assert verify_login(client, new_options, credential).status_code == 401  # wrong challenge
    options = login_options(client)
    assert (
        verify_login(client, options, authenticator.assertion(options)).status_code == 401
    )  # stale counter
    options = login_options(client)
    clock.advance(minutes=5)
    assert (
        verify_login(client, options, authenticator.assertion(options, count=2)).status_code == 400
    )


def test_registration_requires_auth_password_and_ownership(client, auth):
    assert client.get("/auth/passkeys").status_code == 401
    assert (
        client.post(
            "/auth/passkeys/register/options", json={"current_password": "mocneHaslo123"}
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/auth/passkeys/register/options", headers=auth, json={"current_password": "wrong"}
        ).status_code
        == 400
    )
    other = register_and_login(client, "other@example.com")
    options = registration_options(client, auth)
    authenticator = Authenticator()
    body = {
        "challenge_id": options["challenge_id"],
        "credential": authenticator.registration(options),
        "name": "Test",
    }
    assert (
        client.post("/auth/passkeys/register/verify", headers=other, json=body).status_code == 400
    )
    result = client.post("/auth/passkeys/register/verify", headers=auth, json=body)
    assert result.status_code == 201
    assert client.post("/auth/passkeys/register/verify", headers=auth, json=body).status_code == 400
    key_id = result.json()["id"]
    assert client.get("/auth/passkeys", headers=other).json() == []
    assert (
        client.patch(
            f"/auth/passkeys/{key_id}", headers=other, json={"name": "Hijacked"}
        ).status_code
        == 404
    )
    assert client.delete(f"/auth/passkeys/{key_id}", headers=other).status_code == 404
    assert (
        client.patch(f"/auth/passkeys/{key_id}", headers=auth, json={"name": "   "}).status_code
        == 422
    )


def test_duplicate_key_cannot_be_reassigned_and_handle_is_stable(client, auth):
    authenticator, _ = enroll(client, auth)
    first_handle = authenticator.handle
    options = registration_options(client, auth)
    assert options["public_key"]["user"]["id"] == first_handle
    assert options["public_key"]["excludeCredentials"][0]["id"] == b64(authenticator.id)
    other = register_and_login(client, "other@example.com")
    options = registration_options(client, other)
    assert (
        client.post(
            "/auth/passkeys/register/verify",
            headers=other,
            json={
                "challenge_id": options["challenge_id"],
                "credential": authenticator.registration(options),
                "name": "Copy",
            },
        ).status_code
        == 409
    )


def test_ceremony_purposes_cannot_be_swapped(client, auth):
    authenticator, _ = enroll(client, auth)
    options = registration_options(client, auth)
    assert verify_login(client, options, authenticator.assertion(options)).status_code == 400


def test_invalid_payload_and_expired_cleanup(client, auth, clock, db):
    options = login_options(client)
    assert verify_login(client, options, {"id": {}}).status_code == 401
    options = login_options(client)
    clock.advance(minutes=6)
    fresh = login_options(client)
    assert db.get(PasskeyChallenge, options["challenge_id"]) is None
    assert db.get(PasskeyChallenge, fresh["challenge_id"]) is not None
    assert verify_login(client, fresh, {"id": "x" * 40000}).status_code == 422


def test_account_deletion_cascades_and_admin_login_preserves_role(client, auth, db):
    from app.models.user import User

    user = db.scalar(select(User).where(User.email == "anna@example.com"))
    user.is_admin = True
    db.commit()
    authenticator, _ = enroll(client, auth)
    options = login_options(client)
    tokens = verify_login(client, options, authenticator.assertion(options)).json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    assert client.get("/admin/overview", headers=headers).status_code == 200
    registration_options(client, headers)
    assert client.delete("/users/me", headers=headers).status_code == 204
    assert db.scalar(select(Passkey)) is None
    assert db.scalar(select(PasskeyChallenge).where(PasskeyChallenge.user_id == user.id)) is None


def test_registration_expiry_and_limit(client, auth, clock):
    options = registration_options(client, auth)
    credential = Authenticator().registration(options)
    clock.advance(minutes=5)
    assert (
        client.post(
            "/auth/passkeys/register/verify",
            headers=auth,
            json={
                "challenge_id": options["challenge_id"],
                "credential": credential,
                "name": "Expired",
            },
        ).status_code
        == 400
    )
    # An already issued challenge must not bypass the limit after other tabs add keys.
    pending = registration_options(client, auth)
    for _ in range(10):
        enroll(client, auth)
    assert (
        client.post(
            "/auth/passkeys/register/options",
            headers=auth,
            json={"current_password": "mocneHaslo123"},
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/auth/passkeys/register/verify",
            headers=auth,
            json={
                "challenge_id": pending["challenge_id"],
                "credential": Authenticator().registration(pending),
                "name": "Over limit",
            },
        ).status_code
        == 409
    )


def test_cross_origin_iframe_registration_rejected(client, auth):
    options = registration_options(client, auth)
    credential = Authenticator().registration(options)
    encoded = credential["response"]["clientDataJSON"]
    data = json.loads(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)))
    data["crossOrigin"] = True
    credential["response"]["clientDataJSON"] = b64(json.dumps(data).encode())
    assert (
        client.post(
            "/auth/passkeys/register/verify",
            headers=auth,
            json={
                "challenge_id": options["challenge_id"],
                "credential": credential,
                "name": "Frame",
            },
        ).status_code
        == 400
    )


def test_synced_passkeys_with_zero_counters_can_log_in_repeatedly(client, auth):
    authenticator, _ = enroll(client, auth)
    for _ in range(2):
        options = login_options(client)
        assert (
            verify_login(client, options, authenticator.assertion(options, count=0)).status_code
            == 200
        )

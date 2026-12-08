import pytest
from sqlalchemy import func, select

from app.models.gamification import XpEvent
from app.models.user import User
from tests.helpers import register_and_login


@pytest.fixture
def admin(client, db):
    headers = register_and_login(client, "admin@example.com")
    user = db.scalar(select(User).where(User.email == "admin@example.com"))
    user.is_admin = True
    db.commit()
    return headers


@pytest.mark.parametrize("path", ["/admin/overview", "/admin/users", "/admin/users/1"])
def test_admin_routes_require_role(client, auth, path):
    assert client.get(path).status_code == 401
    assert client.get(path, headers=auth).status_code == 403


def test_cannot_self_promote(client, auth):
    result = client.patch("/users/me", headers=auth, json={"is_admin": True})
    assert result.json()["is_admin"] is False
    result = client.post(
        "/auth/register",
        json={
            "email": "hacker@example.com",
            "password": "strongPassword123",
            "is_admin": True,
        },
    )
    assert result.json()["is_admin"] is False


def test_admin_access_and_revocation_use_live_database_role(client, db, admin):
    assert client.get("/users/me", headers=admin).json()["is_admin"] is True
    assert client.get("/admin/users", headers=admin).status_code == 200
    user = db.scalar(select(User).where(User.email == "admin@example.com"))
    user.is_admin = False
    db.commit()
    assert client.get("/admin/users", headers=admin).status_code == 403


def test_admin_filters_pagination_and_overview(client, onboarded, admin):
    register_and_login(client, "pending@example.com")
    result = client.get("/admin/overview", headers=admin).json()
    assert result == {
        "users": 3,
        "onboarded": 1,
        "administrators": 1,
        "substances": 1,
        "cravings_survived": 0,
    }
    result = client.get("/admin/users?q=ANNA&status=onboarded", headers=admin).json()
    assert result["total"] == 1
    assert result["items"][0]["email"] == "anna@example.com"
    assert client.get("/admin/users?q=%25", headers=admin).json()["total"] == 0
    assert client.get("/admin/users?status=admin", headers=admin).json()["total"] == 1
    assert client.get("/admin/users?status=pending", headers=admin).json()["total"] == 2
    first = client.get("/admin/users?limit=1", headers=admin).json()
    second = client.get("/admin/users?limit=1&offset=1", headers=admin).json()
    assert first["total"] == 3
    assert first["items"][0]["id"] != second["items"][0]["id"]
    assert client.get("/admin/users?offset=100", headers=admin).json()["items"] == []
    assert client.get("/admin/users?limit=101", headers=admin).status_code == 422
    assert client.get("/admin/users?offset=-1", headers=admin).status_code == 422
    assert client.get("/admin/users/99999", headers=admin).status_code == 404


def test_detail_is_private_and_read_only_with_live_counters(client, onboarded, admin, db, clock):
    headers = onboarded["headers"]
    client.post("/declarations", headers=headers)
    craving = client.post(
        "/cravings",
        headers=headers,
        json={
            "substance_id": onboarded["substance_id"],
            "intensity": 5,
        },
    ).json()["craving"]["id"]
    client.post(f"/cravings/{craving}/survive", headers=headers, json={"note": "PRIVATE JOURNAL"})
    user_id = client.get("/users/me", headers=headers).json()["id"]
    xp_before = db.get(User, user_id).xp
    events_before = db.scalar(select(func.count()).select_from(XpEvent))
    clock.advance(days=8)
    result = client.get(f"/admin/users/{user_id}", headers=admin)
    assert result.status_code == 200
    data = result.json()
    assert data["xp"] == xp_before
    assert data["streak_current"] == 0
    assert data["money_saved"] == 80
    assert data["cravings_survived"] == 1
    assert data["substances"][0]["abstinence_days"] == 8
    for secret in ("PRIVATE JOURNAL", "password_hash", "reason", "reflection", "trigger_note"):
        assert secret not in result.text
    db.expire_all()
    assert db.get(User, user_id).xp == xp_before
    assert db.get(User, user_id).streak_current == 1
    assert db.scalar(select(func.count()).select_from(XpEvent)) == events_before

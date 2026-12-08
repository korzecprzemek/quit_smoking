from app.models.user import User


def _declare(client, headers):
    response = client.post("/declarations", headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["reward"]["streak"]


def _streak(client, headers):
    return client.get("/streak", headers=headers).json()


def _give_tokens(db, email, amount):
    from sqlalchemy import select

    user = db.scalar(select(User).where(User.email == email))
    user.tokens = amount
    db.commit()


def test_streak_grows_one_per_active_day_and_is_idempotent_within_a_day(client, onboarded, clock):
    headers = onboarded["headers"]
    assert _declare(client, headers)["current"] == 1
    mission = client.get("/missions/today", headers=headers).json()["items"][0]
    done = client.post(f"/missions/{mission['id']}/complete", headers=headers).json()
    assert done["reward"]["streak"]["current"] == 1  # same day, still 1

    clock.advance(days=1)
    assert _declare(client, headers)["current"] == 2
    clock.advance(days=1)
    streak = _declare(client, headers)
    assert (streak["current"], streak["best"]) == (3, 3)


def test_unfinished_today_does_not_break_the_streak(client, onboarded, clock):
    headers = onboarded["headers"]
    _declare(client, headers)
    clock.advance(days=1)  # a new day has begun, nothing done yet
    assert _streak(client, headers)["current"] == 1


def test_missed_day_breaks_the_streak_but_keeps_the_best(client, onboarded, clock):
    headers = onboarded["headers"]
    _declare(client, headers)
    clock.advance(days=1)
    _declare(client, headers)
    clock.advance(days=3)  # missed two days

    streak = _streak(client, headers)
    assert (streak["current"], streak["best"]) == (0, 2)
    assert streak["repair"]["available"] is False  # too late to repair
    assert [e["kind"] for e in streak["recent_events"]] == ["broken"]


def test_relapse_does_not_touch_the_streak(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    _declare(client, headers)
    clock.advance(days=1)
    _declare(client, headers)
    clock.advance(hours=1)
    client.post(f"/substances/{sid}/relapses", headers=headers, json={})
    streak = _streak(client, headers)
    assert (streak["current"], streak["best"]) == (2, 2)


def test_freeze_bridges_a_missed_day(client, onboarded, clock, db):
    headers = onboarded["headers"]
    _declare(client, headers)
    _give_tokens(db, "anna@example.com", 100)
    bought = client.post("/streak/freezes", headers=headers)
    assert bought.status_code == 201 and bought.json()["freezes"] == 1

    clock.advance(days=2)  # one day missed
    streak = _streak(client, headers)
    assert streak["current"] == 1 and streak["freezes"] == 0  # freeze spent, streak alive
    assert streak["recent_events"][0]["kind"] == "freeze_used"

    assert _declare(client, headers)["current"] == 2  # the frozen day is bridged, not counted


def test_freeze_is_not_wasted_when_it_cannot_save_the_streak(client, onboarded, clock, db):
    headers = onboarded["headers"]
    _declare(client, headers)
    _give_tokens(db, "anna@example.com", 100)
    client.post("/streak/freezes", headers=headers)

    clock.advance(days=3)  # two days missed, one freeze is not enough
    streak = _streak(client, headers)
    assert streak["current"] == 0 and streak["freezes"] == 1


def test_buying_a_freeze_needs_tokens_and_has_a_limit(client, onboarded, db):
    headers = onboarded["headers"]
    poor = client.post("/streak/freezes", headers=headers)
    assert poor.status_code == 409 and poor.json()["code"] == "insufficient_tokens"

    _give_tokens(db, "anna@example.com", 500)
    assert client.post("/streak/freezes", headers=headers).status_code == 201
    assert client.post("/streak/freezes", headers=headers).status_code == 201
    third = client.post("/streak/freezes", headers=headers)
    assert third.status_code == 409 and third.json()["code"] == "freeze_limit_reached"
    assert client.get("/progress", headers=headers).json()["tokens"] == 500 - 2 * 30


def test_lost_streak_can_be_repaired_with_a_double_mission(client, onboarded, clock):
    headers = onboarded["headers"]
    _declare(client, headers)
    clock.advance(days=1)
    _declare(client, headers)  # streak 2
    clock.advance(days=2)  # missed exactly one day

    streak = _streak(client, headers)
    assert streak["current"] == 0
    repair = streak["repair"]
    assert repair["available"] and repair["lost_streak"] == 2
    assert repair["missions_required"] == 2 and repair["missions_completed_today"] == 0

    missions = client.get("/missions/today", headers=headers).json()["items"]
    first = client.post(f"/missions/{missions[0]['id']}/complete", headers=headers).json()
    assert first["reward"]["streak"]["current"] == 1  # a fresh streak begins...
    assert first["reward"]["streak"]["repair"]["available"] is True  # ...repair still pending

    second = client.post(f"/missions/{missions[1]['id']}/complete", headers=headers).json()
    restored = second["reward"]["streak"]
    assert restored["current"] == 3  # lost 2 + today
    assert restored["repair"]["available"] is False
    assert restored["recent_events"][0]["kind"] == "repaired"


def test_repair_window_closes_after_24_hours(client, onboarded, clock):
    headers = onboarded["headers"]
    _declare(client, headers)
    clock.advance(days=2)  # day missed -> repair window = the whole of today
    assert _streak(client, headers)["repair"]["available"] is True

    clock.advance(days=1)  # tomorrow: window over
    streak = _streak(client, headers)
    assert streak["repair"]["available"] is False

    missions = client.get("/missions/today", headers=headers).json()["items"]
    for m in missions[:2]:
        client.post(f"/missions/{m['id']}/complete", headers=headers)
    assert _streak(client, headers)["current"] == 1  # nothing restored


def test_streak_days_follow_the_users_timezone(client, auth, clock):
    # 23:30 UTC is already the next day in Warsaw (UTC+1 in November).
    from tests.helpers import substance_payload

    clock.advance(hours=13, minutes=30)  # 2026-11-24 23:30 UTC
    client.post(
        "/onboarding",
        headers=auth,
        json={
            "substances": [substance_payload(clock, quit_at=clock.iso(days=-1))],
            "timezone": "Europe/Warsaw",
        },
    )
    streak = _declare(client, auth)
    assert streak["last_active_on"] == "2026-11-25"

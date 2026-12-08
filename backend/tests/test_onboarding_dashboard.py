from tests.helpers import register_and_login, substance_payload


def test_onboarding_creates_substances_goal_and_settings(client, auth, clock):
    response = client.post(
        "/onboarding",
        headers=auth,
        json={
            "substances": [
                substance_payload(clock, type="cigarettes", daily_use=15, unit_price=1.25),
                substance_payload(clock, type="alcohol", name="Piwo", daily_use=2, unit_price=8),
            ],
            "notification_time": "20:00",
            "timezone": "Europe/Warsaw",
            "savings_goal": {"name": "Słuchawki", "target_amount": 400},
        },
    )
    assert response.status_code == 201
    assert len(response.json()["substance_ids"]) == 2
    assert response.json()["user"]["onboarding_completed"] is True

    substances = client.get("/substances", headers=auth).json()
    assert [s["name"] for s in substances] == ["Papierosy", "Piwo"]  # default name from type
    goal = client.get("/goal", headers=auth).json()
    assert goal["name"] == "Słuchawki" and goal["progress_percent"] == 0


def test_onboarding_only_once(client, onboarded, clock):
    again = client.post(
        "/onboarding",
        headers=onboarded["headers"],
        json={"substances": [substance_payload(clock)]},
    )
    assert again.status_code == 409


def test_onboarding_validation(client, auth, clock):
    assert client.post("/onboarding", headers=auth, json={"substances": []}).status_code == 422
    naive = substance_payload(clock, quit_at="2026-11-24T10:00:00")  # no timezone
    assert client.post("/onboarding", headers=auth, json={"substances": [naive]}).status_code == 422
    free = substance_payload(clock, daily_use=0)
    assert client.post("/onboarding", headers=auth, json={"substances": [free]}).status_code == 422


def test_dashboard_counts_doses_and_money(client, onboarded, clock):
    clock.advance(days=2, hours=12)  # 2.5 days, 10 cigarettes/day at 1 zl
    dash = client.get("/dashboard", headers=onboarded["headers"]).json()

    stats = dash["substances"][0]["stats"]
    assert stats["abstinence_seconds"] == int(2.5 * 86400)
    assert stats["doses_avoided"] == 25
    assert stats["money_saved"] == 25.0
    assert dash["totals"] == {
        "money_saved": 25.0,
        "doses_avoided": 25,
        "cravings_survived": 0,
        "relapses": 0,
    }
    assert dash["level"]["level"] == 1
    assert dash["today"]["missions_total"] == 3


def test_future_quit_date_counts_nothing_yet(client, auth, clock):
    client.post(
        "/onboarding",
        headers=auth,
        json={"substances": [substance_payload(clock, quit_at=clock.iso(days=3))]},
    )
    stats = client.get("/substances", headers=auth).json()[0]["stats"]
    assert stats["abstinence_seconds"] == 0
    assert stats["doses_avoided"] == 0


def test_users_cannot_see_each_others_data(client, onboarded, clock):
    other = register_and_login(client, "ola@example.com")
    sid = onboarded["substance_id"]

    assert client.get(f"/substances/{sid}", headers=other).status_code == 404
    assert client.delete(f"/substances/{sid}", headers=other).status_code == 404
    assert client.post(f"/substances/{sid}/relapses", headers=other, json={}).status_code == 404
    assert (
        client.post(
            "/cravings", headers=other, json={"substance_id": sid, "intensity": 5}
        ).status_code
        == 404
    )
    assert client.get("/substances", headers=other).json() == []

    craving = client.post(
        "/cravings", headers=onboarded["headers"], json={"substance_id": sid, "intensity": 5}
    ).json()["craving"]
    assert client.get(f"/cravings/{craving['id']}", headers=other).status_code == 404
    assert (
        client.post(f"/cravings/{craving['id']}/survive", headers=other, json={}).status_code == 404
    )
    assert client.get("/cravings", headers=other).json()["total"] == 0


def test_substance_update_and_delete(client, onboarded):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    updated = client.patch(
        f"/substances/{sid}", headers=headers, json={"daily_use": 20, "reason": "Dla córki"}
    ).json()
    assert updated["daily_use"] == 20 and updated["reason"] == "Dla córki"
    assert client.delete(f"/substances/{sid}", headers=headers).status_code == 204
    assert client.get("/substances", headers=headers).json() == []


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}

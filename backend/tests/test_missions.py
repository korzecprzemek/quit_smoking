def _today(client, headers):
    return client.get("/missions/today", headers=headers).json()


def test_three_random_missions_are_assigned_and_stay_stable(client, onboarded):
    headers = onboarded["headers"]
    first = _today(client, headers)
    assert first["total_count"] == 3 and first["completed_count"] == 0
    assert len({m["mission"]["code"] for m in first["items"]}) == 3  # no duplicates
    assert all(m["mission"]["kind"] == "daily" for m in first["items"])

    again = _today(client, headers)
    assert [m["id"] for m in again["items"]] == [m["id"] for m in first["items"]]


def test_new_day_new_missions(client, onboarded, clock):
    headers = onboarded["headers"]
    first_ids = {m["id"] for m in _today(client, headers)["items"]}
    clock.advance(days=1)
    second = _today(client, headers)
    assert second["total_count"] == 3
    assert not first_ids & {m["id"] for m in second["items"]}


def test_completing_missions_gives_xp_up_to_the_daily_limit(client, onboarded):
    headers = onboarded["headers"]
    missions = _today(client, headers)["items"]

    rewards = []
    for m in missions:
        response = client.post(f"/missions/{m['id']}/complete", headers=headers)
        assert response.status_code == 200
        rewards.append(response.json()["reward"]["xp_awarded"])
    assert rewards == [10, 10, 10]
    assert _today(client, headers)["completed_count"] == 3

    # same mission twice -> conflict
    again = client.post(f"/missions/{missions[0]['id']}/complete", headers=headers)
    assert again.status_code == 409 and again.json()["code"] == "already_completed"


def test_completing_a_mission_counts_the_day_for_the_streak(client, onboarded):
    headers = onboarded["headers"]
    assert client.get("/streak", headers=headers).json()["current"] == 0
    mission = _today(client, headers)["items"][0]
    reward = client.post(f"/missions/{mission['id']}/complete", headers=headers).json()["reward"]
    assert reward["streak"]["current"] == 1
    assert reward["streak"]["active_today"] is True


def test_yesterdays_mission_cannot_be_completed(client, onboarded, clock):
    headers = onboarded["headers"]
    mission = _today(client, headers)["items"][0]
    clock.advance(days=1)
    response = client.post(f"/missions/{mission['id']}/complete", headers=headers)
    assert response.status_code == 409 and response.json()["code"] == "mission_expired"


def test_unknown_mission_is_404(client, onboarded):
    assert client.post("/missions/99999/complete", headers=onboarded["headers"]).status_code == 404


def test_weekly_missions_progress_automatically_and_pay_tokens(client, onboarded):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    weekly = client.get("/missions/weekly", headers=headers).json()
    assert weekly["week_start"] == "2026-11-23"
    by_code = {m["mission"]["code"]: m for m in weekly["items"]}
    assert by_code["weekly_cravings"]["progress"] == 0

    for _ in range(5):
        craving = client.post(
            "/cravings", headers=headers, json={"substance_id": sid, "intensity": 5}
        ).json()["craving"]
        done = client.post(f"/cravings/{craving['id']}/survive", headers=headers, json={}).json()

    weekly = client.get("/missions/weekly", headers=headers).json()
    mission = {m["mission"]["code"]: m for m in weekly["items"]}["weekly_cravings"]
    assert mission["status"] == "completed" and mission["tokens_awarded"] == 10
    # 10 tokens from the weekly mission + the badges earned on the way (1 craving -> 5 tokens)
    assert done["reward"]["tokens_awarded"] >= 10
    transactions = client.get("/progress/token-transactions", headers=headers).json()["items"]
    assert any(t["reason"] == "weekly_mission" and t["amount"] == 10 for t in transactions)


def test_weekly_mission_is_not_paid_twice(client, onboarded):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    for _ in range(7):
        craving = client.post(
            "/cravings", headers=headers, json={"substance_id": sid, "intensity": 5}
        ).json()["craving"]
        client.post(f"/cravings/{craving['id']}/survive", headers=headers, json={})
    paid = [
        t
        for t in client.get("/progress/token-transactions", headers=headers).json()["items"]
        if t["reason"] == "weekly_mission"
    ]
    assert len(paid) == 1


def test_manual_completion_of_weekly_mission_is_rejected(client, onboarded):
    headers = onboarded["headers"]
    weekly = client.get("/missions/weekly", headers=headers).json()["items"][0]
    response = client.post(f"/missions/{weekly['id']}/complete", headers=headers)
    assert response.status_code == 409 and response.json()["code"] == "not_completable"

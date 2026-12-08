def _declare(client, headers):
    return client.post("/declarations", headers=headers)


def test_relapse_resets_only_the_abstinence_counter(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]

    # Build up some state: streak, XP, a badge, savings.
    assert _declare(client, headers).status_code == 201
    clock.advance(days=3)
    before = client.get("/dashboard", headers=headers).json()
    assert before["substances"][0]["stats"]["money_saved"] == 30.0
    assert any(
        b["code"] == "abstinence_3d" and b["earned"]
        for b in client.get("/badges", headers=headers).json()
    )

    result = client.post(f"/substances/{sid}/relapses", headers=headers, json={"trigger": "stress"})
    assert result.status_code == 201
    body = result.json()

    stats = body["substance"]["stats"]
    assert stats["abstinence_seconds"] == 0  # the counter is reset...
    assert stats["record_seconds"] == 3 * 86400  # ...the record is not
    assert stats["money_saved"] == 30.0  # savings stay
    assert stats["relapse_count"] == 1
    assert body["relapse"]["abstinence_seconds"] == 3 * 86400

    after = client.get("/dashboard", headers=headers).json()
    assert after["level"]["xp"] >= before["level"]["xp"]  # nothing is taken away
    assert after["streak"]["best"] == before["streak"]["best"]
    assert after["streak"]["current"] == before["streak"]["current"]
    assert any(
        b["code"] == "abstinence_3d" and b["earned"]
        for b in client.get("/badges", headers=headers).json()
    )

    clock.advance(days=1)
    later = client.get("/substances", headers=headers).json()[0]["stats"]
    assert later["abstinence_seconds"] == 86400
    assert later["record_seconds"] == 3 * 86400
    assert later["total_abstinent_seconds"] == 4 * 86400
    assert later["money_saved"] == 40.0


def test_reflection_is_rewarded_once_per_day(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    clock.advance(hours=1)

    first = client.post(
        f"/substances/{sid}/relapses", headers=headers, json={"reflection": "Stres w pracy"}
    ).json()
    assert first["reward"]["xp_awarded"] == 5

    clock.advance(minutes=5)
    second = client.post(
        f"/substances/{sid}/relapses", headers=headers, json={"reflection": "Znowu"}
    ).json()
    assert second["reward"]["xp_awarded"] == 0  # daily limit of 1


def test_reflection_can_be_added_later_but_pays_once(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    clock.advance(hours=1)
    relapse = client.post(f"/substances/{sid}/relapses", headers=headers, json={}).json()["relapse"]
    assert relapse["reflection"] is None

    paid = client.patch(
        f"/relapses/{relapse['id']}", headers=headers, json={"reflection": "Zmęczenie"}
    )
    assert paid.json()["reward"]["xp_awarded"] == 5
    again = client.patch(
        f"/relapses/{relapse['id']}", headers=headers, json={"reflection": "Zmęczenie i stres"}
    )
    assert again.json()["reward"]["xp_awarded"] == 0
    assert again.json()["relapse"]["reflection"] == "Zmęczenie i stres"


def test_invalid_relapse_times(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    future = client.post(
        f"/substances/{sid}/relapses", headers=headers, json={"occurred_at": clock.iso(hours=1)}
    )
    assert future.status_code == 422 and future.json()["code"] == "relapse_in_future"

    before_quit = client.post(
        f"/substances/{sid}/relapses", headers=headers, json={"occurred_at": clock.iso(days=-1)}
    )
    assert before_quit.status_code == 422
    assert before_quit.json()["code"] == "relapse_before_abstinence"


def test_backdated_relapse_measures_abstinence_up_to_that_moment(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    clock.advance(days=5)
    result = client.post(
        f"/substances/{sid}/relapses", headers=headers, json={"occurred_at": clock.iso(days=-3)}
    ).json()
    assert result["relapse"]["abstinence_seconds"] == 2 * 86400
    # the new abstinence started at the relapse, 3 days ago
    assert result["substance"]["stats"]["abstinence_seconds"] == 3 * 86400


def test_quit_date_is_locked_after_a_relapse(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    clock.advance(hours=1)
    client.post(f"/substances/{sid}/relapses", headers=headers, json={})
    response = client.patch(
        f"/substances/{sid}", headers=headers, json={"quit_at": clock.iso(days=-1)}
    )
    assert response.status_code == 409


def test_full_week_without_relapse_pays_xp_once(client, onboarded, clock):
    headers = onboarded["headers"]
    clock.advance(days=15)  # two full weeks
    first = client.get("/progress", headers=headers).json()
    assert first["level"]["xp"] == 40  # 2 x 20
    again = client.get("/progress", headers=headers).json()
    assert again["level"]["xp"] == 40  # idempotent

    events = client.get("/progress/xp-events", headers=headers).json()
    assert [e["source"] for e in events["items"]] == ["week_survived", "week_survived"]


def test_relapse_after_a_full_week_still_pays_that_week(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    clock.advance(days=8)
    client.post(f"/substances/{sid}/relapses", headers=headers, json={})
    assert client.get("/progress", headers=headers).json()["level"]["xp"] == 20
    # ...and the week counter starts again from the relapse
    clock.advance(days=6)
    assert client.get("/progress", headers=headers).json()["level"]["xp"] == 20
    clock.advance(days=1)
    assert client.get("/progress", headers=headers).json()["level"]["xp"] == 40

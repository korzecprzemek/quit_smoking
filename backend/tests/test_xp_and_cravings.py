import pytest

from app.services.ledger import level_for_xp, level_info


@pytest.mark.parametrize(
    ("xp", "level"),
    [(0, 1), (99, 1), (100, 2), (299, 2), (300, 3), (599, 3), (600, 4), (1000, 5), (10_000, 14)],
)
def test_level_thresholds(xp, level):
    assert level_for_xp(xp) == level


def test_level_info_is_consistent():
    info = level_info(150)
    assert (info.level, info.level_start_xp, info.next_level_xp) == (2, 100, 300)
    assert (info.xp_into_level, info.xp_to_next) == (50, 150)


def test_daily_declaration_gives_5_xp_once_a_day(client, onboarded, clock):
    headers = onboarded["headers"]
    first = client.post("/declarations", headers=headers)
    assert first.status_code == 201
    assert first.json()["reward"]["xp_awarded"] == 5

    second = client.post("/declarations", headers=headers)
    assert second.status_code == 409 and second.json()["code"] == "already_declared"
    assert client.get("/declarations/today", headers=headers).json()["declared"] is True

    clock.advance(days=1)
    assert client.get("/declarations/today", headers=headers).json()["declared"] is False
    assert client.post("/declarations", headers=headers).json()["reward"]["xp_awarded"] == 5


def test_sos_flow_returns_reason_and_exercise_and_rewards_survival(client, onboarded):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    start = client.post(
        "/cravings",
        headers=headers,
        json={"substance_id": sid, "intensity": 8, "trigger": "stress"},
    )
    assert start.status_code == 201
    body = start.json()
    assert body["reason"] == "Zdrowie"
    assert body["exercise"]["kind"] == "sos"
    assert body["craving"]["status"] == "active"

    done = client.post(
        f"/cravings/{body['craving']['id']}/survive",
        headers=headers,
        json={"note": "Poszłam na spacer"},
    )
    assert done.status_code == 200
    assert done.json()["reward"]["xp_awarded"] == 15
    assert done.json()["craving"]["status"] == "survived"
    assert done.json()["craving"]["note"] == "Poszłam na spacer"

    # closed cravings cannot be closed again
    again = client.post(f"/cravings/{body['craving']['id']}/survive", headers=headers, json={})
    assert again.status_code == 409


def test_craving_intensity_is_validated(client, onboarded):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    for bad in (0, 11):
        response = client.post(
            "/cravings", headers=headers, json={"substance_id": sid, "intensity": bad}
        )
        assert response.status_code == 422


def test_survived_craving_xp_has_a_daily_cap(client, onboarded):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    awarded = []
    for _ in range(7):
        craving = client.post(
            "/cravings", headers=headers, json={"substance_id": sid, "intensity": 5}
        ).json()["craving"]
        done = client.post(f"/cravings/{craving['id']}/survive", headers=headers, json={}).json()
        awarded.append(done["reward"]["xp_awarded"])
    assert awarded == [15, 15, 15, 15, 15, 0, 0]


def test_journal_lists_filters_and_paginates(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    ids = []
    for i in range(3):
        clock.advance(minutes=10)
        ids.append(
            client.post(
                "/cravings",
                headers=headers,
                json={"substance_id": sid, "intensity": 3 + i, "trigger": "boredom"},
            ).json()["craving"]["id"]
        )
    client.post(f"/cravings/{ids[0]}/survive", headers=headers, json={})

    page = client.get("/cravings", headers=headers, params={"limit": 2}).json()
    assert page["total"] == 3 and len(page["items"]) == 2
    assert page["items"][0]["id"] == ids[2]  # newest first

    survived = client.get("/cravings", headers=headers, params={"status": "survived"}).json()
    assert [c["id"] for c in survived["items"]] == [ids[0]]

    today = clock.now.date().isoformat()
    in_range = client.get(
        "/cravings", headers=headers, params={"from_date": today, "to_date": today}
    )
    assert in_range.json()["total"] == 3
    empty = client.get("/cravings", headers=headers, params={"from_date": "2030-01-01"})
    assert empty.json()["total"] == 0


def test_relapse_can_close_an_active_craving(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    craving = client.post(
        "/cravings", headers=headers, json={"substance_id": sid, "intensity": 9}
    ).json()["craving"]
    clock.advance(hours=1)
    relapse = client.post(
        f"/substances/{sid}/relapses", headers=headers, json={"craving_id": craving["id"]}
    )
    assert relapse.status_code == 201
    assert client.get(f"/cravings/{craving['id']}", headers=headers).json()["status"] == "relapsed"
    # it can no longer be marked as survived
    assert (
        client.post(f"/cravings/{craving['id']}/survive", headers=headers, json={}).status_code
        == 409
    )


def test_journal_note_can_be_edited(client, onboarded):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    craving = client.post(
        "/cravings", headers=headers, json={"substance_id": sid, "intensity": 4}
    ).json()["craving"]
    edited = client.patch(
        f"/cravings/{craving['id']}", headers=headers, json={"note": "Kawa pomogła"}
    )
    assert edited.json()["note"] == "Kawa pomogła"

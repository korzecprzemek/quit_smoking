from tests.helpers import substance_payload


def _badges(client, headers):
    return client.get("/badges", headers=headers).json()


def _earned(client, headers):
    return {(b["code"], b["substance_id"]) for b in _badges(client, headers) if b["earned"]}


def test_time_badges_are_per_substance_and_pay_tokens(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    assert _earned(client, headers) == set()

    clock.advance(days=1, minutes=1)
    assert ("abstinence_1d", sid) in _earned(client, headers)
    assert ("abstinence_3d", sid) not in _earned(client, headers)
    assert client.get("/progress", headers=headers).json()["tokens"] >= 5

    clock.advance(days=7)
    earned = _earned(client, headers)
    assert {("abstinence_3d", sid), ("abstinence_7d", sid)} <= earned


def test_badges_are_awarded_once_even_if_listed_repeatedly(client, onboarded, clock):
    headers = onboarded["headers"]
    clock.advance(days=1, minutes=1)
    _badges(client, headers)
    tokens = client.get("/progress", headers=headers).json()["tokens"]
    _badges(client, headers)
    _badges(client, headers)
    assert client.get("/progress", headers=headers).json()["tokens"] == tokens


def test_savings_badges(client, onboarded, clock):
    headers = onboarded["headers"]
    clock.advance(days=5, minutes=1)  # 50 zl
    assert ("savings_50", None) in _earned(client, headers)
    assert ("savings_100", None) not in _earned(client, headers)


def test_craving_badges_and_reward_payload(client, onboarded):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    craving = client.post(
        "/cravings", headers=headers, json={"substance_id": sid, "intensity": 5}
    ).json()["craving"]
    reward = client.post(f"/cravings/{craving['id']}/survive", headers=headers, json={}).json()[
        "reward"
    ]
    assert [b["code"] for b in reward["new_badges"]] == ["cravings_1"]
    assert reward["tokens_awarded"] == 5


def test_streak_badge_survives_a_lost_streak(client, onboarded, clock):
    headers = onboarded["headers"]
    for _ in range(7):
        client.post("/declarations", headers=headers)
        clock.advance(days=1)
    assert ("streak_7", None) in _earned(client, headers)
    clock.advance(days=10)  # streak is lost
    assert client.get("/streak", headers=headers).json()["current"] == 0
    assert ("streak_7", None) in _earned(client, headers)


def test_level_up_is_reported(client, onboarded, clock):
    headers = onboarded["headers"]
    clock.advance(days=36)  # 5 weeks x 20 XP = 100 XP -> level 2
    progress = client.get("/progress", headers=headers).json()
    assert progress["level"]["level"] == 2

    rules = {r["source"]: r for r in progress["xp_rules"]}
    assert rules["mission"]["amount"] == 10 and rules["mission"]["daily_limit"] == 3
    assert rules["declaration"]["amount"] == 5


def test_savings_goal_progress_and_achievement(client, auth, clock):
    client.post(
        "/onboarding",
        headers=auth,
        json={
            "substances": [substance_payload(clock, daily_use=10, unit_price=1)],
            "timezone": "UTC",
            "savings_goal": {"name": "Słuchawki", "target_amount": 40},
        },
    )
    clock.advance(days=2)  # 20 zl
    goal = client.get("/goal", headers=auth).json()
    assert goal["saved_amount"] == 20 and goal["progress_percent"] == 50
    assert goal["remaining_amount"] == 20 and goal["achieved"] is False

    clock.advance(days=2)  # 40 zl
    goal = client.get("/goal", headers=auth).json()
    assert goal["achieved"] is True and goal["progress_percent"] == 100
    assert ("savings_goal", None) in _earned(client, auth)


def test_new_goal_counts_only_savings_made_after_setting_it(client, onboarded, clock):
    headers = onboarded["headers"]
    clock.advance(days=3)  # 30 zl already saved
    goal = client.put("/goal", headers=headers, json={"name": "Rower", "target_amount": 100}).json()
    assert goal["saved_amount"] == 0
    clock.advance(days=1)
    assert client.get("/goal", headers=headers).json()["saved_amount"] == 10

    assert client.delete("/goal", headers=headers).status_code == 204
    assert client.get("/goal", headers=headers).status_code == 404


def test_weekly_summary_with_comparison(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    # previous week (Mon 16 - Sun 22 Nov): the account did not exist yet -> no activity
    # this week (Mon 23 - Sun 29 Nov): clock is Tuesday 24th, 10:00
    for trigger in ("stress", "stress", "coffee"):
        craving = client.post(
            "/cravings",
            headers=headers,
            json={"substance_id": sid, "intensity": 6, "trigger": trigger},
        ).json()["craving"]
        client.post(f"/cravings/{craving['id']}/survive", headers=headers, json={})
    client.post("/declarations", headers=headers)
    clock.advance(days=1)
    clock.advance(days=1)

    summary = client.get(
        "/summaries/weekly", headers=headers, params={"week_start": "2026-11-23"}
    ).json()
    current = summary["current"]
    assert summary["is_complete"] is False
    assert current["week_start"] == "2026-11-23" and current["week_end"] == "2026-11-29"
    assert current["cravings_survived"] == 3
    assert current["top_trigger"] == "stress" and current["top_trigger_count"] == 2
    assert current["declarations"] == 1
    assert current["xp_gained"] == 3 * 15 + 5
    # quit at Tue 10:00; by Thu 10:00 two full days = 20 cigarettes = 20 zl
    assert current["doses_avoided"] == 20 and current["money_saved"] == 20.0
    assert summary["previous"]["cravings_survived"] == 0
    assert summary["change"]["cravings_survived"] == 3
    assert summary["change"]["money_saved"] == 20.0


def test_weekly_summary_defaults_to_the_last_completed_week(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    craving = client.post(
        "/cravings", headers=headers, json={"substance_id": sid, "intensity": 6}
    ).json()["craving"]
    client.post(f"/cravings/{craving['id']}/survive", headers=headers, json={})

    clock.advance(days=7)  # next Tuesday: the week of the craving is now complete
    summary = client.get("/summaries/weekly", headers=headers).json()
    assert summary["is_complete"] is True
    assert summary["current"]["week_start"] == "2026-11-23"
    assert summary["current"]["cravings_survived"] == 1
    # abstinent from Tue 10:00 to the end of Sunday = 5 d 14 h = 5.58 days x 10 -> 55 doses
    assert summary["current"]["doses_avoided"] == 55


def test_weekly_summary_rejects_bad_weeks(client, onboarded):
    headers = onboarded["headers"]
    not_monday = client.get(
        "/summaries/weekly", headers=headers, params={"week_start": "2026-11-24"}
    )
    assert not_monday.status_code == 422 and not_monday.json()["code"] == "invalid_week"
    future = client.get("/summaries/weekly", headers=headers, params={"week_start": "2026-12-07"})
    assert future.status_code == 422


def test_weekly_summary_money_ignores_time_spent_relapsed(client, onboarded, clock):
    headers, sid = onboarded["headers"], onboarded["substance_id"]
    clock.advance(days=1)
    client.post(f"/substances/{sid}/relapses", headers=headers, json={"trigger": "social"})
    summary = client.get(
        "/summaries/weekly", headers=headers, params={"week_start": "2026-11-23"}
    ).json()["current"]
    assert summary["relapses"] == 1 and summary["top_trigger"] == "social"
    assert summary["money_saved"] == 10.0  # one abstinent day, then the counter restarted

from tests.helpers import register_and_login


def test_register_login_and_me(client):
    headers = register_and_login(client, "Anna@Example.com")
    me = client.get("/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "anna@example.com"  # normalised
    assert me.json()["onboarding_completed"] is False
    assert "password" not in me.text


def test_duplicate_email_is_rejected_case_insensitively(client):
    register_and_login(client, "anna@example.com")
    response = client.post(
        "/auth/register", json={"email": "ANNA@example.com", "password": "mocneHaslo123"}
    )
    assert response.status_code == 409
    assert response.json()["code"] == "email_taken"


def test_weak_password_is_rejected(client):
    response = client.post("/auth/register", json={"email": "b@example.com", "password": "short"})
    assert response.status_code == 422


def test_wrong_password_and_unknown_user_look_the_same(client):
    register_and_login(client)
    wrong = client.post(
        "/auth/login", json={"email": "anna@example.com", "password": "zlehaslo123"}
    )
    unknown = client.post(
        "/auth/login", json={"email": "nikt@example.com", "password": "zlehaslo123"}
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_protected_endpoint_needs_token(client):
    assert client.get("/dashboard").status_code == 401
    bad = client.get("/dashboard", headers={"Authorization": "Bearer nonsense"})
    assert bad.status_code == 401
    assert bad.json()["code"] == "invalid_token"


def test_swagger_form_login(client):
    register_and_login(client)
    response = client.post(
        "/auth/token", data={"username": "anna@example.com", "password": "mocneHaslo123"}
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_refresh_flow_and_token_types_are_not_interchangeable(client):
    register_and_login(client)
    tokens = client.post(
        "/auth/login", json={"email": "anna@example.com", "password": "mocneHaslo123"}
    ).json()

    refreshed = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200

    # access token must not work as a refresh token, nor vice versa
    assert (
        client.post("/auth/refresh", json={"refresh_token": tokens["access_token"]}).status_code
        == 401
    )
    as_access = client.get(
        "/users/me", headers={"Authorization": f"Bearer {tokens['refresh_token']}"}
    )
    assert as_access.status_code == 401


def test_change_password(client, auth):
    wrong = client.put(
        "/users/me/password",
        headers=auth,
        json={"current_password": "zle-haslo-123", "new_password": "noweHaslo456"},
    )
    assert wrong.status_code == 400
    ok = client.put(
        "/users/me/password",
        headers=auth,
        json={"current_password": "mocneHaslo123", "new_password": "noweHaslo456"},
    )
    assert ok.status_code == 204
    assert (
        client.post(
            "/auth/login", json={"email": "anna@example.com", "password": "noweHaslo456"}
        ).status_code
        == 200
    )


def test_update_profile_validates_timezone(client, auth):
    bad = client.patch("/users/me", headers=auth, json={"timezone": "Mars/Olympus"})
    assert bad.status_code == 422
    ok = client.patch(
        "/users/me", headers=auth, json={"timezone": "Europe/Berlin", "notification_time": "20:30"}
    )
    assert ok.json()["timezone"] == "Europe/Berlin"
    assert ok.json()["notification_time"] == "20:30:00"


def test_delete_account_removes_everything(client, onboarded, clock):
    headers = onboarded["headers"]
    assert client.delete("/users/me", headers=headers).status_code == 204
    # the (still formally valid) token now points to nobody
    assert client.get("/dashboard", headers=headers).status_code == 401

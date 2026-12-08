from datetime import datetime, timedelta

from fastapi.testclient import TestClient


class Clock:
    """A movable 'now' injected into the API."""

    def __init__(self, now: datetime):
        self.now = now

    def advance(self, **kwargs) -> None:
        self.now += timedelta(**kwargs)

    def iso(self, **delta) -> str:
        return (self.now + timedelta(**delta)).isoformat()


def register_and_login(client: TestClient, email: str = "anna@example.com") -> dict:
    password = "mocneHaslo123"
    response = client.post("/auth/register", json={"email": email, "password": password})
    assert response.status_code == 201, response.text
    tokens = client.post("/auth/login", json={"email": email, "password": password}).json()
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def substance_payload(clock: Clock, **overrides) -> dict:
    payload = {
        "type": "cigarettes",
        "quit_at": clock.iso(),
        "daily_use": 10,
        "unit_price": 1.0,
        "reason": "Zdrowie",
    }
    payload.update(overrides)
    return payload

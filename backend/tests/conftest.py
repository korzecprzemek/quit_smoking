import os

# Must be set before `app` is imported.
os.environ.update(
    ENVIRONMENT="test",
    DATABASE_URL="sqlite://",
    SEED_ON_STARTUP="false",
    SECRET_KEY="test-secret-key-test-secret-key-test-secret-key",
)

from datetime import UTC, datetime  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.models  # noqa: E402,F401  (registers all tables)
from app.api.deps import get_now  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.seed import seed_catalog  # noqa: E402
from app.db.session import get_db, make_engine  # noqa: E402
from app.main import app  # noqa: E402
from tests.helpers import Clock, register_and_login, substance_payload  # noqa: E402


@pytest.fixture
def clock() -> Clock:
    # A Tuesday, 10:00 UTC. The week starts on Monday 2026-11-23.
    return Clock(datetime(2026, 11, 24, 10, 0, tzinfo=UTC))


@pytest.fixture
def session_factory():
    engine = make_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        seed_catalog(db)
    yield factory
    engine.dispose()


@pytest.fixture
def db(session_factory) -> Session:
    """A separate session for tests that need to poke the database directly."""
    with session_factory() as session:
        yield session


@pytest.fixture
def client(session_factory, clock):
    def override_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_now] = lambda: clock.now
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth(client) -> dict:
    return register_and_login(client)


@pytest.fixture
def onboarded(client, auth, clock):
    """A user who quit cigarettes 'now' (10/day, 1 zl per cigarette), timezone UTC."""
    response = client.post(
        "/onboarding",
        headers=auth,
        json={"substances": [substance_payload(clock)], "timezone": "UTC"},
    )
    assert response.status_code == 201, response.text
    return {"headers": auth, "substance_id": response.json()["substance_ids"][0]}

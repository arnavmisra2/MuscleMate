import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.database import Base, get_db
from app.main import app
from app.models.user import Role, User

PASSWORD = "Test@1234"


@pytest.fixture()
def api():
    """A throwaway in-memory database, so tests never touch musclemate.db."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with Session() as db:
        db.add_all(
            [
                User(name="Olivia Owner", email="owner@example.com", password_hash=hash_password(PASSWORD), role=Role.owner),
                User(name="Tara Trainer", email="trainer@example.com", password_hash=hash_password(PASSWORD), role=Role.trainer),
                User(name="Carl Client", email="carl@example.com", password_hash=hash_password(PASSWORD), role=Role.client),
                User(name="Cora Client", email="cora@example.com", password_hash=hash_password(PASSWORD), role=Role.client),
            ]
        )
        db.commit()

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def token_for(api, email):
    res = api.post("/auth/login", data={"username": email, "password": PASSWORD})
    assert res.status_code == 200
    return {"Authorization": "Bearer " + res.json()["access_token"]}


def test_no_token_is_rejected(api):
    assert api.get("/owner/summary").status_code == 401


def test_client_is_forbidden(api):
    assert api.get("/owner/summary", headers=token_for(api, "carl@example.com")).status_code == 403


def test_trainer_is_forbidden(api):
    assert api.get("/owner/summary", headers=token_for(api, "trainer@example.com")).status_code == 403


def test_me_returns_each_accounts_registered_role(api):
    for email, expected_role in [
        ("owner@example.com", "owner"),
        ("trainer@example.com", "trainer"),
        ("carl@example.com", "client"),
    ]:
        response = api.get("/auth/me", headers=token_for(api, email))
        assert response.status_code == 200
        assert response.json()["role"] == expected_role


def test_owner_gets_correct_counts(api):
    res = api.get("/owner/summary", headers=token_for(api, "owner@example.com"))
    assert res.status_code == 200
    data = res.json()
    assert data["clients"] == 2
    assert data["trainers"] == 1
    assert data["new_clients_7d"] == 2
    assert len(data["recent_clients"]) == 2


def test_summary_never_leaks_password_hashes(api):
    res = api.get("/owner/summary", headers=token_for(api, "owner@example.com"))
    assert "password" not in res.text
    assert "$2b$" not in res.text


def test_recent_clients_are_newest_first(api):
    res = api.get("/owner/summary", headers=token_for(api, "owner@example.com"))
    names = [c["name"] for c in res.json()["recent_clients"]]
    assert names == ["Cora Client", "Carl Client"]

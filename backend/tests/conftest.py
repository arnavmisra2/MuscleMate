from datetime import date
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core import clock
from app.core.security import hash_password
from app.database import Base, get_db
from app.main import app
from app.models.user import Role, User

PASSWORD = "Test@1234"
PASSWORD_HASH = hash_password(PASSWORD)  # hashing is slow on purpose, so do it once
TODAY = date(2026, 12, 23)


@pytest.fixture()
def ctx(monkeypatch):
    """Throwaway in-memory database, a fixed 'today', and ready-made logins."""
    monkeypatch.setattr(clock, "gym_today", lambda: TODAY)

    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    ids = {}
    with Session() as db:
        for key, name, email, role in [
            ("owner", "Olivia Owner", "owner@example.com", Role.owner),
            ("trainer", "Tara Trainer", "trainer@example.com", Role.trainer),
            ("asha", "Asha Verma", "asha@example.com", Role.client),
            ("rohan", "Rohan Mehta", "rohan@example.com", Role.client),
            ("meera", "Meera Iyer", "meera@example.com", Role.client),
        ]:
            u = User(name=name, email=email, password_hash=PASSWORD_HASH, role=role)
            db.add(u)
            db.flush()
            ids[key] = u.id
        db.commit()

    def override():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    client = TestClient(app)

    def headers(email):
        res = client.post("/auth/login", data={"username": email, "password": PASSWORD})
        assert res.status_code == 200
        return {"Authorization": "Bearer " + res.json()["access_token"]}

    yield SimpleNamespace(
        client=client, ids=ids, Session=Session,
        owner=headers("owner@example.com"),
        trainer=headers("trainer@example.com"),
        asha=headers("asha@example.com"),
    )
    app.dependency_overrides.clear()

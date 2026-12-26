import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models
from app.core.security import hash_password
from app.database import Base
from app.models.user import Role, User
from app.seed.create_owner import create_initial_owner


def test_bootstrap_creates_first_owner_with_validated_credentials():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    with Session() as db:
        owner = create_initial_owner(db, " First Owner ", "OWNER@example.com", "StrongPass123")
        assert owner.name == "First Owner"
        assert owner.email == "owner@example.com"
        assert owner.role == Role.owner
        assert owner.password_hash != "StrongPass123"

        with pytest.raises(ValueError, match="owner already exists"):
            create_initial_owner(db, "Second Owner", "second@example.com", "StrongPass123")


def test_bootstrap_rejects_email_already_used_by_member(ctx):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        db.add(User(
            name="Existing Member",
            email="asha@example.com",
            password_hash=hash_password("ExistingPass123"),
            role=Role.client,
        ))
        db.commit()
        with pytest.raises(ValueError, match="already registered"):
            create_initial_owner(db, "Asha Owner", "asha@example.com", "StrongPass123")

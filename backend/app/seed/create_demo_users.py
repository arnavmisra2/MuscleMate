from sqlalchemy import select

from app import models  # noqa: F401
from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.user import Role, User

# DEVELOPMENT ONLY. Never run this against a real, deployed database.
DEMO_USERS = [
    ("Gym Owner", "owner@musclemate.test", "Owner@1234", Role.owner),
    ("Demo Trainer", "trainer@musclemate.test", "Trainer@1234", Role.trainer),
    ("Second Trainer", "trainer2@musclemate.test", "Trainer2@1234", Role.trainer),
    ("Demo Client", "client@musclemate.test", "Client@1234", Role.client),
]


def main():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for name, email, password, role in DEMO_USERS:
            if db.scalar(select(User).where(User.email == email)):
                print(f"Skipped (already exists): {email}")
                continue
            db.add(
                User(
                    name=name,
                    email=email,
                    password_hash=hash_password(password),
                    role=role,
                )
            )
            print(f"Created {role.value}: {email}")
        db.commit()


if __name__ == "__main__":
    main()
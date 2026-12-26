"""Create the first gym owner interactively; public signup stays member-only."""

from getpass import getpass

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app import models  # noqa: F401
from app.core.config import settings
from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.user import Role, User
from app.schemas.user import UserRegister


def create_initial_owner(db: Session, name: str, email: str, password: str) -> User:
    data = UserRegister(name=name.strip(), email=email.strip().lower(), password=password)
    if db.scalar(select(User.id).where(User.role == Role.owner)) is not None:
        raise ValueError("A gym owner already exists. Sign in with an owner account.")
    if db.scalar(select(User.id).where(User.email == data.email)) is not None:
        raise ValueError("That email is already registered with another role.")

    owner = User(
        name=data.name.strip(),
        email=data.email.lower(),
        password_hash=hash_password(data.password),
        role=Role.owner,
    )
    db.add(owner)
    db.commit()
    db.refresh(owner)
    return owner


def main() -> None:
    if settings.AUTO_CREATE_SCHEMA:
        Base.metadata.create_all(bind=engine)
    elif not inspect(engine).has_table("users"):
        raise SystemExit("Database tables are missing. Run `alembic upgrade head` first.")

    name = input("Gym owner's name: ").strip()
    email = input("Gym owner's email: ").strip()
    password = getpass("Choose a password (8+ chars, letters and numbers): ")
    confirmation = getpass("Confirm password: ")
    if password != confirmation:
        raise SystemExit("Passwords did not match.")

    try:
        with SessionLocal() as db:
            owner = create_initial_owner(db, name, email, password)
    except ValueError as error:
        raise SystemExit(str(error)) from None

    print(f"Created initial gym owner: {owner.email}")


if __name__ == "__main__":
    main()

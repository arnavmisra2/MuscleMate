import hashlib
import hmac
import math
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.core.config import settings
from app.database import get_db
from app.models.auth_security import LoginFailure
from app.models.user import Role, User
from app.schemas.user import Token, UserOut, UserRegister

router = APIRouter(prefix="/auth", tags=["auth"])
LOGIN_WINDOW = timedelta(minutes=15)
LOGIN_FAILURE_LIMITS = {"account": 10, "ip": 50}
LOGIN_FAILURE_RETENTION = timedelta(days=1)
DUMMY_PASSWORD_HASH = hash_password("MuscleMate-invalid-login-check-9217")


def _failure_fingerprint(scope: str, value: str) -> str:
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        f"{scope}:{value}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def _retry_after(db: Session, subjects: list[tuple[str, str]], now: datetime) -> int | None:
    cutoff = now - LOGIN_WINDOW
    for scope, subject_hash in subjects:
        count, oldest = db.execute(
            select(func.count(LoginFailure.id), func.min(LoginFailure.failed_at)).where(
                LoginFailure.scope == scope,
                LoginFailure.subject_hash == subject_hash,
                LoginFailure.failed_at >= cutoff,
            )
        ).one()
        if count >= LOGIN_FAILURE_LIMITS[scope] and oldest is not None:
            return max(1, math.ceil(((oldest + LOGIN_WINDOW) - now).total_seconds()))
    return None


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: UserRegister, db: Session = Depends(get_db)):
    email = data.email.lower()

    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        name=data.name.strip(),
        email=email,
        password_hash=hash_password(data.password),
        role=Role.client,  # public sign-up is always a client
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    # The form field is called "username", but we use the email there.
    email = form.username.strip().lower()
    client_ip = request.client.host if request.client else "unknown"
    subjects = [
        ("account", _failure_fingerprint("account", email)),
        ("ip", _failure_fingerprint("ip", client_ip)),
    ]
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    retry_after = _retry_after(db, subjects, now)
    if retry_after is not None:
        raise HTTPException(
            status_code=429,
            detail="Too many failed login attempts. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    user = db.scalar(select(User).where(User.email == email))

    password_hash = user.password_hash if user is not None else DUMMY_PASSWORD_HASH
    if not verify_password(form.password, password_hash):
        db.add_all([
            LoginFailure(scope=scope, subject_hash=subject_hash, failed_at=now)
            for scope, subject_hash in subjects
        ])
        db.execute(delete(LoginFailure).where(LoginFailure.failed_at < now - LOGIN_FAILURE_RETENTION))
        db.commit()
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    db.execute(delete(LoginFailure).where(
        LoginFailure.scope == "account",
        LoginFailure.subject_hash == subjects[0][1],
    ))
    db.commit()
    token = create_access_token(user.id, user.role.value)
    return Token(access_token=token)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user

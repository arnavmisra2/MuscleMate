from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.database import get_db
from app.models.user import Role, User
from app.schemas.owner import OwnerSummary

# The dependency on the router protects EVERY route added to it later.
router = APIRouter(
    prefix="/owner",
    tags=["owner"],
    dependencies=[Depends(require_role(Role.owner))],
)


def count_users(db: Session, role: Role, since: datetime | None = None) -> int:
    query = select(func.count()).select_from(User).where(User.role == role)
    if since is not None:
        query = query.where(User.created_at >= since)
    return db.scalar(query) or 0


@router.get("/summary", response_model=OwnerSummary)
def summary(db: Session = Depends(get_db)):
    # created_at is stored as UTC without a timezone, so compare like with like.
    week_ago = (datetime.now(timezone.utc) - timedelta(days=7)).replace(tzinfo=None)

    recent = db.scalars(
        select(User)
        .where(User.role == Role.client)
        .order_by(User.created_at.desc(), User.id.desc())
        .limit(5)
    ).all()

    return OwnerSummary(
        clients=count_users(db, Role.client),
        trainers=count_users(db, Role.trainer),
        new_clients_7d=count_users(db, Role.client, since=week_ago),
        recent_clients=recent,
    )

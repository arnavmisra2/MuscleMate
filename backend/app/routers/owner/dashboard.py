from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.membership import Membership
from app.models.payment import Payment
from app.models.attendance import Attendance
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

    today = clock.gym_today()
    active_memberships = db.scalar(
        select(func.count(func.distinct(Membership.member_id))).where(
            Membership.cancelled_at.is_(None),
            Membership.start_date <= today,
            Membership.end_date >= today,
        )
    ) or 0

    check_ins_today = db.scalar(
        select(func.count()).select_from(Attendance).where(Attendance.checked_in_on == today)
    ) or 0

    month_start = today.replace(day=1)
    month_end = date(today.year + 1, 1, 1) if today.month == 12 else date(today.year, today.month + 1, 1)
    revenue_this_month = db.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(
            Payment.paid_on >= month_start,
            Payment.paid_on < month_end,
        )
    ) or 0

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
        active_memberships=active_memberships,
        check_ins_today=int(check_ins_today),
        revenue_this_month=int(revenue_this_month),
        recent_clients=recent,
    )

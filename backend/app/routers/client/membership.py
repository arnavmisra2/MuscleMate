from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.membership import Membership
from app.models.user import Role, User
from app.schemas.client import ClientMembershipItem, ClientMembershipPage
from app.services import memberships as membership_rules

router = APIRouter(prefix="/client", tags=["client"])


def _membership_item(membership: Membership, today) -> ClientMembershipItem:
    status = membership_rules.status_of(membership, today)
    days_remaining = max((membership.end_date - today).days + 1, 0) if status == "active" else None
    return ClientMembershipItem(
        id=membership.id,
        plan_name=membership.plan_name,
        price=membership.price,
        start_date=membership.start_date,
        end_date=membership.end_date,
        status=status,
        days_remaining=days_remaining,
    )


@router.get("/membership", response_model=ClientMembershipPage)
def my_membership(
    user: User = Depends(require_role(Role.client)),
    db: Session = Depends(get_db),
):
    today = clock.gym_today()
    memberships = db.scalars(
        select(Membership)
        .where(Membership.member_id == user.id)
        .order_by(Membership.start_date.desc(), Membership.id.desc())
    ).all()
    items = [_membership_item(m, today) for m in memberships]

    status, current_model = membership_rules.member_status(memberships, today)
    current = None
    if current_model is not None:
        current = _membership_item(current_model, today)

    return ClientMembershipPage(
        today=today,
        current=current,
        memberships=items,
    )

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.payment import Payment


def totals_by_membership(db: Session, membership_ids: list[int]) -> dict[int, int]:
    if not membership_ids:
        return {}
    rows = db.execute(
        select(Payment.membership_id, func.sum(Payment.amount))
        .where(Payment.membership_id.in_(membership_ids))
        .group_by(Payment.membership_id)
    ).all()
    return {membership_id: int(total or 0) for membership_id, total in rows}


def total_paid(db: Session, membership_id: int) -> int:
    return totals_by_membership(db, [membership_id]).get(membership_id, 0)


def due_amount(price: int, paid_amount: int) -> int:
    return max(price - paid_amount, 0)


def status_for(price: int, paid_amount: int) -> str:
    return "paid" if due_amount(price, paid_amount) == 0 else "unpaid"

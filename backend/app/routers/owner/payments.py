from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.membership import Membership
from app.models.payment import Payment
from app.models.user import Role, User
from app.schemas.payment import (
    PaymentCreate,
    PaymentDueMembership,
    PaymentDues,
    PaymentPage,
    PaymentRow,
)
from app.services import payments as rules

router = APIRouter(
    prefix="/owner/payments",
    tags=["owner: payments"],
    dependencies=[Depends(require_role(Role.owner))],
)


def _month_bounds(value: str | None, today: date) -> tuple[str, date, date]:
    label = value or today.strftime("%Y-%m")
    try:
        if len(label) != 7 or label[4] != "-":
            raise ValueError
        year = int(label[:4])
        month = int(label[5:])
        start = date(year, month, 1)
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="Month must use YYYY-MM format") from None

    if month == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month + 1, 1)
    return label, start, end


def _row(payment: Payment, membership: Membership, user: User) -> PaymentRow:
    return PaymentRow(
        id=payment.id,
        membership_id=membership.id,
        member_id=user.id,
        member_name=user.name,
        member_email=user.email,
        plan_name=membership.plan_name,
        amount=payment.amount,
        method=payment.method,
        paid_on=payment.paid_on,
        note=payment.note,
        created_at=payment.created_at,
    )


@router.get("", response_model=PaymentPage)
def list_payments(
    month: str | None = Query(default=None, min_length=7, max_length=7),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    today = clock.gym_today()
    month_label, start, end = _month_bounds(month, today)
    date_filter = (Payment.paid_on >= start, Payment.paid_on < end)

    month_total = db.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(*date_filter)
    ) or 0
    total_count = db.scalar(
        select(func.count(Payment.id)).where(*date_filter)
    ) or 0
    rows = db.execute(
        select(Payment, Membership, User)
        .join(Membership, Payment.membership_id == Membership.id)
        .join(User, Membership.member_id == User.id)
        .where(*date_filter)
        .order_by(Payment.paid_on.desc(), Payment.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    return PaymentPage(
        month=month_label,
        today=today,
        month_total=int(month_total),
        total_count=int(total_count),
        limit=limit,
        offset=offset,
        items=[_row(payment, membership, user) for payment, membership, user in rows],
    )


@router.get("/due", response_model=PaymentDues)
def unpaid_memberships(db: Session = Depends(get_db)):
    today = clock.gym_today()
    rows = db.execute(
        select(Membership, User)
        .join(User, Membership.member_id == User.id)
        .where(User.role == Role.client)
        .order_by(User.name, Membership.start_date.desc(), Membership.id.desc())
    ).all()
    totals = rules.totals_by_membership(db, [membership.id for membership, _ in rows])

    items = []
    for membership, user in rows:
        paid = totals.get(membership.id, 0)
        due = rules.due_amount(membership.price, paid)
        if due:
            items.append(PaymentDueMembership(
                membership_id=membership.id,
                member_id=user.id,
                member_name=user.name,
                member_email=user.email,
                plan_name=membership.plan_name,
                price=membership.price,
                paid_amount=paid,
                due_amount=due,
                start_date=membership.start_date,
                end_date=membership.end_date,
            ))
    return PaymentDues(today=today, items=items)


@router.post("", response_model=PaymentRow, status_code=201)
def record_payment(data: PaymentCreate, db: Session = Depends(get_db)):
    today = clock.gym_today()
    if data.paid_on > today:
        raise HTTPException(status_code=400, detail="Payment date cannot be in the future")

    membership = db.get(Membership, data.membership_id)
    if membership is None:
        raise HTTPException(status_code=404, detail="Membership not found")
    user = db.get(User, membership.member_id)
    if user is None or user.role != Role.client:
        raise HTTPException(status_code=404, detail="Member not found")

    paid = rules.total_paid(db, membership.id)
    due = rules.due_amount(membership.price, paid)
    if not due:
        raise HTTPException(status_code=400, detail="This membership is already paid")
    if data.amount > due:
        raise HTTPException(status_code=400, detail="Payment cannot exceed the remaining balance")

    payment = Payment(
        membership_id=membership.id,
        amount=data.amount,
        method=data.method,
        paid_on=data.paid_on,
        note=data.note.strip(),
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return _row(payment, membership, user)

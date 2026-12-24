from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.membership import Membership, MembershipPlan
from app.models.user import Role, User
from app.schemas.membership import AssignPlan, MemberDetail, MemberList, MemberRow, MembershipOut
from app.services import memberships as rules
from app.services import payments as payment_rules

router = APIRouter(
    prefix="/owner/members",
    tags=["owner: members"],
    dependencies=[Depends(require_role(Role.owner))],
)


def _membership_out(m: Membership, today, paid_amount: int = 0) -> MembershipOut:
    return MembershipOut(
        id=m.id, plan_name=m.plan_name, price=m.price,
        start_date=m.start_date, end_date=m.end_date,
        status=rules.status_of(m, today),
        payment_status=payment_rules.status_for(m.price, paid_amount),
        paid_amount=paid_amount,
        due_amount=payment_rules.due_amount(m.price, paid_amount),
    )


def _get_client(db: Session, member_id: int) -> User:
    user = db.get(User, member_id)
    if user is None or user.role != Role.client:
        raise HTTPException(status_code=404, detail="Member not found")
    return user


def _memberships_by_member(db: Session, member_ids: list[int]) -> dict[int, list[Membership]]:
    grouped: dict[int, list[Membership]] = {i: [] for i in member_ids}
    if member_ids:
        for m in db.scalars(select(Membership).where(Membership.member_id.in_(member_ids))):
            grouped[m.member_id].append(m)
    return grouped


@router.get("", response_model=MemberList)
def list_members(
    q: str = Query(default="", max_length=100),
    status: Literal["active", "upcoming", "expired", "none"] | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    today = clock.gym_today()

    query = select(User).where(User.role == Role.client).order_by(User.name, User.id)
    q = q.strip()
    if q:
        query = query.where(or_(User.name.icontains(q, autoescape=True), User.email.icontains(q, autoescape=True)))
    clients = db.scalars(query).all()

    grouped = _memberships_by_member(db, [c.id for c in clients])
    payment_totals = payment_rules.totals_by_membership(
        db, [m.id for memberships in grouped.values() for m in memberships]
    )
    rows = []
    for c in clients:
        st, shown = rules.member_status(grouped[c.id], today)
        if status and st != status:
            continue
        rows.append(MemberRow(
            id=c.id, name=c.name, email=c.email, joined=c.created_at, status=st,
            plan_name=shown.plan_name if shown else None,
            ends_on=shown.end_date if shown else None,
            payment_status=(payment_rules.status_for(shown.price, payment_totals.get(shown.id, 0)) if shown else None),
            paid_amount=(payment_totals.get(shown.id, 0) if shown else None),
            due_amount=(payment_rules.due_amount(shown.price, payment_totals.get(shown.id, 0)) if shown else None),
        ))

    return MemberList(total=len(rows), limit=limit, offset=offset, items=rows[offset: offset + limit])


@router.get("/{member_id}", response_model=MemberDetail)
def member_detail(member_id: int, db: Session = Depends(get_db)):
    today = clock.gym_today()
    user = _get_client(db, member_id)
    history = db.scalars(
        select(Membership).where(Membership.member_id == member_id).order_by(Membership.start_date.desc(), Membership.id.desc())
    ).all()
    payment_totals = payment_rules.totals_by_membership(db, [m.id for m in history])
    st, _ = rules.member_status(history, today)
    return MemberDetail(
        id=user.id, name=user.name, email=user.email, joined=user.created_at, status=st,
        memberships=[_membership_out(m, today, payment_totals.get(m.id, 0)) for m in history],
    )


@router.post("/{member_id}/memberships", response_model=MembershipOut, status_code=201)
def assign_plan(member_id: int, data: AssignPlan, db: Session = Depends(get_db)):
    today = clock.gym_today()
    _get_client(db, member_id)

    plan = db.get(MembershipPlan, data.plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    if not plan.is_active:
        raise HTTPException(status_code=400, detail="This plan is inactive. Activate it first.")

    existing = db.scalars(select(Membership).where(Membership.member_id == member_id)).all()
    start = rules.next_start_date(existing, today)

    membership = Membership(
        member_id=member_id, plan_id=plan.id, plan_name=plan.name, price=plan.price,
        start_date=start, end_date=rules.end_date_for(start, plan.duration_days),
    )
    db.add(membership)
    db.commit()
    db.refresh(membership)
    return _membership_out(membership, today)


@router.post("/{member_id}/memberships/{membership_id}/cancel", response_model=MembershipOut)
def cancel_membership(member_id: int, membership_id: int, db: Session = Depends(get_db)):
    from datetime import datetime, timezone

    today = clock.gym_today()
    membership = db.get(Membership, membership_id)
    if membership is None or membership.member_id != member_id:
        raise HTTPException(status_code=404, detail="Membership not found")
    if membership.cancelled_at is not None:
        raise HTTPException(status_code=400, detail="This membership is already cancelled")

    membership.cancelled_at = datetime.now(timezone.utc).replace(tzinfo=None)
    paid_amount = payment_rules.total_paid(db, membership.id)
    db.commit()
    db.refresh(membership)
    return _membership_out(membership, today, paid_amount)

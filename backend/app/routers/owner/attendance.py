from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.core.security import decode_access_token
from app.database import get_db
from app.models.attendance import Attendance
from app.models.membership import Membership
from app.models.user import Role, User
from app.schemas.attendance import AttendanceCheckInRequest, AttendanceItem, AttendancePage
from app.services import memberships as membership_rules

router = APIRouter(
    prefix="/owner/attendance",
    tags=["owner: attendance"],
    dependencies=[Depends(require_role(Role.owner))],
)


def _attendance_item(row) -> AttendanceItem:
    attendance, member, membership = row
    return AttendanceItem(
        id=attendance.id,
        member_id=member.id,
        member_name=member.name,
        member_email=member.email,
        membership_id=membership.id,
        plan_name=membership.plan_name,
        checked_in_on=attendance.checked_in_on,
        checked_in_at=attendance.checked_in_at,
    )


@router.get("", response_model=AttendancePage)
def list_attendance(
    on: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    attendance_day = on or clock.gym_today()
    base = (
        select(Attendance, User, Membership)
        .join(User, Attendance.member_id == User.id)
        .join(Membership, Attendance.membership_id == Membership.id)
        .where(Attendance.checked_in_on == attendance_day)
    )
    rows = db.execute(base.order_by(Attendance.checked_in_at.desc(), Attendance.id.desc()).limit(500)).all()
    total = db.scalar(
        select(func.count()).select_from(Attendance).where(Attendance.checked_in_on == attendance_day)
    ) or 0
    return AttendancePage(date=attendance_day, total=total, items=[_attendance_item(row) for row in rows])


@router.post("/check-in", response_model=AttendanceItem, status_code=201)
def check_in(
    data: AttendanceCheckInRequest,
    owner: User = Depends(require_role(Role.owner)),
    db: Session = Depends(get_db),
):
    claims = decode_access_token(data.token)
    if not claims or claims.get("purpose") != "gym_checkin" or claims.get("role") != Role.client.value:
        raise HTTPException(status_code=401, detail="QR code is invalid or expired. Ask the member to refresh it.")
    try:
        member_id = int(claims.get("sub", ""))
    except (TypeError, ValueError):
        raise HTTPException(status_code=401, detail="QR code is invalid or expired. Ask the member to refresh it.")

    member = db.get(User, member_id)
    if member is None or member.role != Role.client:
        raise HTTPException(status_code=401, detail="QR code is invalid or expired. Ask the member to refresh it.")

    today = clock.gym_today()
    memberships = db.scalars(
        select(Membership)
        .where(Membership.member_id == member.id)
        .order_by(Membership.start_date.desc(), Membership.id.desc())
    ).all()
    status, membership = membership_rules.member_status(memberships, today)
    if status != "active" or membership is None:
        if status == "expired":
            message = "Membership has expired. Check-in refused."
        elif status == "upcoming":
            message = "Membership has not started yet. Check-in refused."
        else:
            message = "Member has no active membership. Check-in refused."
        raise HTTPException(status_code=403, detail=message)

    existing = db.scalar(
        select(Attendance).where(Attendance.member_id == member.id, Attendance.checked_in_on == today)
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail=f"{member.name} already checked in today.")

    entry = Attendance(
        member_id=member.id,
        membership_id=membership.id,
        checked_in_by_id=owner.id,
        checked_in_on=today,
        checked_in_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    db.add(entry)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"{member.name} already checked in today.")
    db.refresh(entry)
    return AttendanceItem(
        id=entry.id,
        member_id=member.id,
        member_name=member.name,
        member_email=member.email,
        membership_id=membership.id,
        plan_name=membership.plan_name,
        checked_in_on=entry.checked_in_on,
        checked_in_at=entry.checked_in_at,
    )

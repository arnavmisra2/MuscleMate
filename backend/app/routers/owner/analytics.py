from datetime import date, datetime, time

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.attendance import Attendance
from app.models.classes import ClassEnrollment, GymClass
from app.models.membership import Membership
from app.models.payment import Payment
from app.models.user import Role, User
from app.schemas.owner import AnalyticsDay, OwnerAnalytics

router = APIRouter(
    prefix="/owner/analytics",
    tags=["owner: analytics"],
    dependencies=[Depends(require_role(Role.owner))],
)


def _month_bounds(value: str | None, today: date) -> tuple[str, date, date]:
    label = value or today.strftime("%Y-%m")
    try:
        if len(label) != 7 or label[4] != "-":
            raise ValueError
        year, month = int(label[:4]), int(label[5:])
        start = date(year, month, 1)
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="Month must use YYYY-MM format") from None
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return label, start, end


@router.get("", response_model=OwnerAnalytics)
def monthly_analytics(
    month: str | None = Query(default=None, min_length=7, max_length=7),
    db: Session = Depends(get_db),
):
    month_label, start, end = _month_bounds(month, clock.gym_today())
    last_day = date.fromordinal(end.toordinal() - 1)
    utc_start = clock.gym_day_start_utc(start)
    utc_end = clock.gym_day_start_utc(end)
    local_start = datetime.combine(start, time.min)
    local_end = datetime.combine(end, time.min)

    new_members = db.scalar(
        select(func.count(User.id)).where(
            User.role == Role.client,
            User.created_at >= utc_start,
            User.created_at < utc_end,
        )
    ) or 0
    active_members = db.scalar(
        select(func.count(func.distinct(Membership.member_id))).where(
            Membership.start_date <= last_day,
            Membership.end_date >= last_day,
            or_(Membership.cancelled_at.is_(None), Membership.cancelled_at >= utc_end),
        )
    ) or 0

    revenue_rows = db.execute(
        select(Payment.paid_on, func.coalesce(func.sum(Payment.amount), 0))
        .where(Payment.paid_on >= start, Payment.paid_on < end)
        .group_by(Payment.paid_on)
    ).all()
    revenue_by_day = {day: int(total or 0) for day, total in revenue_rows}

    attendance_rows = db.execute(
        select(Attendance.checked_in_on, func.count(Attendance.id))
        .where(Attendance.checked_in_on >= start, Attendance.checked_in_on < end)
        .group_by(Attendance.checked_in_on)
    ).all()
    attendance_by_day = {day: int(visits) for day, visits in attendance_rows}
    unique_attendees = db.scalar(
        select(func.count(func.distinct(Attendance.member_id))).where(
            Attendance.checked_in_on >= start,
            Attendance.checked_in_on < end,
        )
    ) or 0

    class_rows = db.execute(
        select(GymClass.id, GymClass.capacity).where(
            GymClass.status == "scheduled",
            GymClass.starts_at >= local_start,
            GymClass.starts_at < local_end,
        )
    ).all()
    class_ids = [class_id for class_id, _capacity in class_rows]
    class_capacity = sum(capacity for _class_id, capacity in class_rows)
    enrollment_rows = db.execute(
        select(ClassEnrollment.status, func.count(ClassEnrollment.id))
        .where(
            ClassEnrollment.class_id.in_(class_ids),
            ClassEnrollment.status.in_(("booked", "waitlisted")),
        )
        .group_by(ClassEnrollment.status)
    ).all() if class_ids else []
    enrollment_by_status = {status: int(count) for status, count in enrollment_rows}
    class_bookings = enrollment_by_status.get("booked", 0)
    class_waitlist = enrollment_by_status.get("waitlisted", 0)

    daily = []
    for offset in range((end - start).days):
        day = date.fromordinal(start.toordinal() + offset)
        daily.append(AnalyticsDay(
            day=day,
            attendance_visits=attendance_by_day.get(day, 0),
            revenue=revenue_by_day.get(day, 0),
        ))

    return OwnerAnalytics(
        month=month_label,
        new_members=int(new_members),
        active_members_at_month_end=int(active_members),
        revenue_collected=sum(revenue_by_day.values()),
        attendance_visits=sum(attendance_by_day.values()),
        unique_attendees=int(unique_attendees),
        classes_scheduled=len(class_rows),
        class_bookings=class_bookings,
        class_waitlist=class_waitlist,
        class_capacity=class_capacity,
        class_fill_percent=round(class_bookings / class_capacity * 100, 1) if class_capacity else 0.0,
        daily=daily,
    )

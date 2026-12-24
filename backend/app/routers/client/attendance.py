from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.attendance import Attendance
from app.models.user import Role, User
from app.schemas.client_attendance import ClientAttendanceMonth

router = APIRouter(prefix="/client", tags=["client"])


@router.get("/attendance", response_model=ClientAttendanceMonth)
def my_attendance(
    year: int | None = Query(default=None, ge=2000, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    user: User = Depends(require_role(Role.client)),
    db: Session = Depends(get_db),
):
    if (year is None) != (month is None):
        raise HTTPException(status_code=422, detail="Provide both year and month, or neither.")

    today = clock.gym_today()
    year = year or today.year
    month = month or today.month
    first_day = date(year, month, 1)
    next_month = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
    attended_days = db.scalars(
        select(Attendance.checked_in_on)
        .where(
            Attendance.member_id == user.id,
            Attendance.checked_in_on >= first_day,
            Attendance.checked_in_on < next_month,
        )
        .order_by(Attendance.checked_in_on)
    ).all()
    return ClientAttendanceMonth(
        month=f"{year:04d}-{month:02d}",
        total_checkins=len(attended_days),
        attended_days=attended_days,
    )

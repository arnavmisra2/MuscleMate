from datetime import date, datetime, timezone
from io import BytesIO

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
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


@router.post("/check-in/image", response_model=AttendanceItem, status_code=201)
async def check_in_image(
    image: UploadFile = File(...),
    owner: User = Depends(require_role(Role.owner)),
    db: Session = Depends(get_db),
):
    """Read a member's QR from a phone photo when live camera APIs are unavailable."""
    max_bytes = 5 * 1024 * 1024
    raw = await image.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise HTTPException(status_code=413, detail="QR image must be 5 MB or smaller.")
    if not raw:
        raise HTTPException(status_code=400, detail="Choose a QR image first.")

    try:
        import zxingcpp
        from PIL import Image, UnidentifiedImageError
    except ImportError:
        raise HTTPException(status_code=503, detail="QR photo scanning is not installed on this server yet.")

    try:
        with Image.open(BytesIO(raw)) as source:
            if source.format not in {"PNG", "JPEG", "WEBP"}:
                raise HTTPException(status_code=415, detail="Use a PNG, JPEG, or WEBP image.")
            width, height = source.size
            if width < 1 or height < 1 or width > 4096 or height > 4096 or width * height > 12_000_000:
                raise HTTPException(status_code=413, detail="QR image dimensions are too large.")
            source.load()
            decoded = zxingcpp.read_barcodes(source.convert("RGB"), formats=zxingcpp.BarcodeFormat.QRCode)
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(status_code=400, detail="That image could not be read. Try another photo.")

    tokens = [code.text.strip() for code in decoded if code.text and code.text.strip()]
    if len(tokens) != 1:
        raise HTTPException(status_code=422, detail="Could not find one clear MuscleMate QR code. Try a closer, brighter photo.")
    if len(tokens[0]) > 1000:
        raise HTTPException(status_code=422, detail="The QR code has an invalid format.")
    return check_in(AttendanceCheckInRequest(token=tokens[0]), owner, db)

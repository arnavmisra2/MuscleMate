from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.classes import ClassEnrollment, GymClass
from app.models.membership import Membership
from app.models.user import Role, User
from app.schemas.classes import ClassActionResult, ClassItem, ClassList
from app.services import classes as class_rules
from app.services import memberships as membership_rules

router = APIRouter(prefix="/client/classes", tags=["client: classes"])


def _class_item(db: Session, gym_class: GymClass, member_id: int) -> ClassItem:
    trainer_name = db.scalar(select(User.name).where(User.id == gym_class.trainer_id)) if gym_class.trainer_id else None
    return ClassItem(**class_rules.item_for(
        gym_class,
        class_rules.enrollments_for(db, gym_class.id),
        member_id,
        trainer_name,
    ))


def _get_class(db: Session, class_id: int, lock: bool = False) -> GymClass:
    query = select(GymClass).where(GymClass.id == class_id)
    if lock:
        query = query.with_for_update()
    gym_class = db.scalar(query)
    if gym_class is None:
        raise HTTPException(status_code=404, detail="Class not found")
    if gym_class.status != "scheduled":
        raise HTTPException(status_code=400, detail="This class is no longer available.")
    return gym_class


@router.get("", response_model=ClassList)
def list_upcoming_classes(user: User = Depends(require_role(Role.client)), db: Session = Depends(get_db)):
    classes = db.scalars(
        select(GymClass)
        .where(GymClass.status == "scheduled", GymClass.starts_at >= clock.gym_now())
        .order_by(GymClass.starts_at, GymClass.id)
    ).all()
    return ClassList(items=[_class_item(db, gym_class, user.id) for gym_class in classes])


@router.post("/{class_id}/booking", response_model=ClassItem, status_code=201)
def book_class(class_id: int, user: User = Depends(require_role(Role.client)), db: Session = Depends(get_db)):
    gym_class = _get_class(db, class_id, lock=True)
    if gym_class.starts_at <= clock.gym_now():
        raise HTTPException(status_code=400, detail="This class has already started.")
    today = clock.gym_today()
    memberships = db.scalars(select(Membership).where(Membership.member_id == user.id)).all()
    status, membership = membership_rules.member_status(memberships, today)
    if status != "active" or membership is None:
        raise HTTPException(status_code=403, detail="An active membership is required to book a class.")
    if membership_rules.status_of(membership, gym_class.starts_at.date()) != "active":
        raise HTTPException(status_code=403, detail="Your membership must cover the class date.")

    existing = db.scalar(
        select(ClassEnrollment).where(ClassEnrollment.class_id == class_id, ClassEnrollment.member_id == user.id)
    )
    if existing and existing.status in class_rules.ACTIVE_ENROLLMENT_STATUSES:
        raise HTTPException(status_code=409, detail="You already have a booking or waitlist place for this class.")

    booked_count = db.scalar(
        select(func.count()).select_from(ClassEnrollment).where(
            ClassEnrollment.class_id == class_id,
            ClassEnrollment.status == "booked",
        )
    ) or 0
    enrollment_status = "booked" if booked_count < gym_class.capacity else "waitlisted"
    if existing:
        existing.status = enrollment_status
        existing.created_at = datetime.now(timezone.utc).replace(tzinfo=None)
        enrollment = existing
    else:
        enrollment = ClassEnrollment(class_id=class_id, member_id=user.id, status=enrollment_status)
        db.add(enrollment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="You already have a booking or waitlist place for this class.")
    db.refresh(enrollment)
    return _class_item(db, gym_class, user.id)


@router.delete("/{class_id}/booking", response_model=ClassActionResult)
def cancel_booking(class_id: int, user: User = Depends(require_role(Role.client)), db: Session = Depends(get_db)):
    gym_class = _get_class(db, class_id, lock=True)
    if gym_class.starts_at <= clock.gym_now():
        raise HTTPException(status_code=400, detail="A booking cannot be cancelled after a class starts.")

    enrollment = db.scalar(
        select(ClassEnrollment).where(ClassEnrollment.class_id == class_id, ClassEnrollment.member_id == user.id)
    )
    if enrollment is None or enrollment.status not in class_rules.ACTIVE_ENROLLMENT_STATUSES:
        raise HTTPException(status_code=404, detail="You do not have an active booking for this class.")

    was_booked = enrollment.status == "booked"
    enrollment.status = "cancelled"
    promoted_member_name = None
    if was_booked:
        next_up = db.scalars(
            select(ClassEnrollment)
            .where(ClassEnrollment.class_id == class_id, ClassEnrollment.status == "waitlisted")
            .order_by(ClassEnrollment.created_at, ClassEnrollment.id)
            .limit(1)
        ).first()
        if next_up:
            next_up.status = "booked"
            member = db.get(User, next_up.member_id)
            promoted_member_name = member.name if member else None
    db.commit()
    return ClassActionResult(
        message="Booking cancelled. A waitlisted member was moved into the open spot." if promoted_member_name else "Booking cancelled.",
        promoted_member_name=promoted_member_name,
    )

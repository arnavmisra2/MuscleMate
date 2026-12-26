from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.classes import ClassEnrollment, GymClass
from app.models.user import Role, User
from app.schemas.classes import (
    ClassActionResult,
    ClassCreate,
    ClassItem,
    ClassList,
    ClassRoster,
    ClassRosterItem,
    ClassTrainerUpdate,
)
from app.services import classes as class_rules

router = APIRouter(
    prefix="/owner/classes",
    tags=["owner: classes"],
    dependencies=[Depends(require_role(Role.owner))],
)


def _trainer_name(db: Session, trainer_id: int | None) -> str | None:
    return db.scalar(select(User.name).where(User.id == trainer_id)) if trainer_id is not None else None


def _class_item(db: Session, gym_class: GymClass) -> ClassItem:
    return ClassItem(**class_rules.item_for(
        gym_class,
        class_rules.enrollments_for(db, gym_class.id),
        trainer_name=_trainer_name(db, gym_class.trainer_id),
    ))


@router.get("", response_model=ClassList)
def list_classes(db: Session = Depends(get_db)):
    classes = db.scalars(select(GymClass).order_by(GymClass.starts_at, GymClass.id)).all()
    return ClassList(items=[_class_item(db, gym_class) for gym_class in classes])


@router.post("", response_model=ClassItem, status_code=201)
def create_class(data: ClassCreate, owner: User = Depends(require_role(Role.owner)), db: Session = Depends(get_db)):
    starts_at = data.starts_at
    if starts_at.tzinfo is not None:
        starts_at = starts_at.astimezone().replace(tzinfo=None)
    if starts_at <= clock.gym_now():
        raise HTTPException(status_code=400, detail="Class start time must be in the future.")

    if data.trainer_id is not None and db.scalar(
        select(User.id).where(User.id == data.trainer_id, User.role == Role.trainer)
    ) is None:
        raise HTTPException(status_code=404, detail="Trainer not found.")

    gym_class = GymClass(
        title=data.title.strip(),
        description=data.description.strip(),
        starts_at=starts_at,
        duration_minutes=data.duration_minutes,
        capacity=data.capacity,
        location=data.location.strip(),
        created_by_id=owner.id,
        trainer_id=data.trainer_id,
    )
    db.add(gym_class)
    db.commit()
    db.refresh(gym_class)
    return _class_item(db, gym_class)


@router.patch("/{class_id}/trainer", response_model=ClassItem)
def update_class_trainer(
    class_id: int,
    data: ClassTrainerUpdate,
    db: Session = Depends(get_db),
):
    gym_class = db.get(GymClass, class_id)
    if gym_class is None:
        raise HTTPException(status_code=404, detail="Class not found")
    if gym_class.status != "scheduled" or gym_class.starts_at <= clock.gym_now():
        raise HTTPException(status_code=400, detail="A trainer can only be changed for a future scheduled class.")
    if data.trainer_id is not None and db.scalar(
        select(User.id).where(User.id == data.trainer_id, User.role == Role.trainer)
    ) is None:
        raise HTTPException(status_code=404, detail="Trainer not found.")

    gym_class.trainer_id = data.trainer_id
    db.commit()
    db.refresh(gym_class)
    return _class_item(db, gym_class)


@router.get("/{class_id}", response_model=ClassRoster)
def class_roster(class_id: int, db: Session = Depends(get_db)):
    gym_class = db.get(GymClass, class_id)
    if gym_class is None:
        raise HTTPException(status_code=404, detail="Class not found")
    enrollments = class_rules.enrollments_for(db, gym_class.id)
    members_by_id = {user.id: user for user in db.scalars(select(User).where(User.id.in_([row.member_id for row in enrollments])))} if enrollments else {}
    members = []
    for enrollment in enrollments:
        user = members_by_id.get(enrollment.member_id)
        if user is None:
            continue
        members.append(ClassRosterItem(
            member_id=user.id,
            name=user.name,
            email=user.email,
            status=enrollment.status,
            waitlist_position=(class_rules.waitlist_position(enrollments, enrollment.id) if enrollment.status == "waitlisted" else None),
        ))
    members.sort(key=lambda item: (item.status != "booked", item.waitlist_position or 0, item.name.casefold()))
    return ClassRoster(gym_class=_class_item(db, gym_class), members=members)


@router.post("/{class_id}/cancel", response_model=ClassActionResult)
def cancel_class(class_id: int, db: Session = Depends(get_db)):
    gym_class = db.scalar(select(GymClass).where(GymClass.id == class_id).with_for_update())
    if gym_class is None:
        raise HTTPException(status_code=404, detail="Class not found")
    if gym_class.status == "cancelled":
        raise HTTPException(status_code=400, detail="This class is already cancelled.")
    if gym_class.starts_at <= clock.gym_now():
        raise HTTPException(status_code=400, detail="A class cannot be cancelled after it starts.")

    gym_class.status = "cancelled"
    enrollments = db.scalars(
        select(ClassEnrollment).where(
            ClassEnrollment.class_id == class_id,
            ClassEnrollment.status.in_(class_rules.ACTIVE_ENROLLMENT_STATUSES),
        )
    ).all()
    for enrollment in enrollments:
        enrollment.status = "cancelled"
    db.commit()
    return ClassActionResult(message="Class cancelled and all active bookings cleared.")

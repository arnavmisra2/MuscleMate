from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.database import get_db
from app.models.classes import GymClass
from app.models.user import Role, User
from app.schemas.classes import ClassItem, ClassList, ClassRoster, ClassRosterItem
from app.services import classes as class_rules

router = APIRouter(
    prefix="/trainer/classes",
    tags=["trainer: classes"],
    dependencies=[Depends(require_role(Role.trainer))],
)


def _class_item(db: Session, gym_class: GymClass) -> ClassItem:
    return ClassItem(**class_rules.item_for(
        gym_class,
        class_rules.enrollments_for(db, gym_class.id),
        trainer_name=db.scalar(select(User.name).where(User.id == gym_class.trainer_id)),
    ))


@router.get("", response_model=ClassList)
def my_classes(trainer: User = Depends(require_role(Role.trainer)), db: Session = Depends(get_db)):
    classes = db.scalars(
        select(GymClass)
        .where(GymClass.trainer_id == trainer.id)
        .order_by(GymClass.starts_at, GymClass.id)
    ).all()
    return ClassList(items=[_class_item(db, gym_class) for gym_class in classes])


@router.get("/{class_id}", response_model=ClassRoster)
def my_class_roster(
    class_id: int,
    trainer: User = Depends(require_role(Role.trainer)),
    db: Session = Depends(get_db),
):
    gym_class = db.scalar(
        select(GymClass).where(GymClass.id == class_id, GymClass.trainer_id == trainer.id)
    )
    if gym_class is None:
        raise HTTPException(status_code=404, detail="Class not found")

    enrollments = class_rules.enrollments_for(db, gym_class.id)
    member_ids = [enrollment.member_id for enrollment in enrollments]
    members_by_id = {
        member.id: member
        for member in db.scalars(select(User).where(User.id.in_(member_ids)))
    } if member_ids else {}
    members = [
        ClassRosterItem(
            member_id=member.id,
            name=member.name,
            email=member.email,
            status=enrollment.status,
            waitlist_position=(
                class_rules.waitlist_position(enrollments, enrollment.id)
                if enrollment.status == "waitlisted"
                else None
            ),
        )
        for enrollment in enrollments
        if (member := members_by_id.get(enrollment.member_id)) is not None
    ]
    members.sort(key=lambda item: (item.status != "booked", item.waitlist_position or 0, item.name.casefold()))
    return ClassRoster(gym_class=_class_item(db, gym_class), members=members)

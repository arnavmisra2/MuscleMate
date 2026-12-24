from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.database import get_db
from app.models.classes import TrainerClientAssignment
from app.models.user import Role, User
from app.schemas.trainers import ChooseTrainer, ClientTrainerPage, TrainerAssignmentResult, TrainerChoice

router = APIRouter(prefix="/client/trainer", tags=["client: trainer"])


def _choice(user: User | None) -> TrainerChoice | None:
    if user is None:
        return None
    return TrainerChoice(id=user.id, name=user.name, email=user.email)


def _page(db: Session, member_id: int) -> ClientTrainerPage:
    trainers = db.scalars(select(User).where(User.role == Role.trainer).order_by(User.name, User.id)).all()
    assignment = db.scalar(
        select(TrainerClientAssignment).where(TrainerClientAssignment.client_id == member_id)
    )
    current = db.get(User, assignment.trainer_id) if assignment else None
    return ClientTrainerPage(current=_choice(current), trainers=[_choice(trainer) for trainer in trainers])


@router.get("", response_model=ClientTrainerPage)
def my_trainer(user: User = Depends(require_role(Role.client)), db: Session = Depends(get_db)):
    return _page(db, user.id)


@router.put("", response_model=TrainerAssignmentResult)
def choose_trainer(
    data: ChooseTrainer,
    user: User = Depends(require_role(Role.client)),
    db: Session = Depends(get_db),
):
    trainer = db.get(User, data.trainer_id)
    if trainer is None or trainer.role != Role.trainer:
        raise HTTPException(status_code=404, detail="Trainer not found")

    assignment = db.scalar(
        select(TrainerClientAssignment).where(TrainerClientAssignment.client_id == user.id)
    )
    if assignment is None:
        assignment = TrainerClientAssignment(trainer_id=trainer.id, client_id=user.id)
        db.add(assignment)
    else:
        assignment.trainer_id = trainer.id
        assignment.assigned_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    return TrainerAssignmentResult(message="Trainer selected.", current=_choice(trainer))


@router.delete("", response_model=TrainerAssignmentResult)
def clear_trainer(user: User = Depends(require_role(Role.client)), db: Session = Depends(get_db)):
    assignment = db.scalar(
        select(TrainerClientAssignment).where(TrainerClientAssignment.client_id == user.id)
    )
    if assignment is None:
        return TrainerAssignmentResult(message="You do not have a trainer selected.", current=None)
    db.delete(assignment)
    db.commit()
    return TrainerAssignmentResult(message="Trainer selection removed.", current=None)

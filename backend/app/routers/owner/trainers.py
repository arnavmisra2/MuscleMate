from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.core.security import hash_password
from app.database import get_db
from app.models.classes import TrainerClientAssignment
from app.models.user import Role, User
from app.schemas.trainers import OwnerTrainerList, OwnerTrainerRow, TrainerCreate
from app.schemas.user import UserOut

router = APIRouter(
    prefix="/owner/trainers",
    tags=["owner: trainers"],
    dependencies=[Depends(require_role(Role.owner))],
)


@router.get("", response_model=OwnerTrainerList)
def list_trainers(db: Session = Depends(get_db)):
    trainers = db.scalars(select(User).where(User.role == Role.trainer).order_by(User.name, User.id)).all()
    counts = dict(db.execute(
        select(TrainerClientAssignment.trainer_id, func.count(TrainerClientAssignment.id))
        .group_by(TrainerClientAssignment.trainer_id)
    ).all())
    return OwnerTrainerList(items=[
        OwnerTrainerRow(
            id=trainer.id,
            name=trainer.name,
            email=trainer.email,
            created_at=trainer.created_at,
            client_count=counts.get(trainer.id, 0),
        )
        for trainer in trainers
    ])


@router.post("", response_model=UserOut, status_code=201)
def create_trainer(data: TrainerCreate, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=400, detail="Email already registered")
    trainer = User(
        name=data.name.strip(),
        email=email,
        password_hash=hash_password(data.password),
        role=Role.trainer,
    )
    db.add(trainer)
    db.commit()
    db.refresh(trainer)
    return trainer

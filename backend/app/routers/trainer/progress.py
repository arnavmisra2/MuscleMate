from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.classes import TrainerClientAssignment
from app.models.user import Role, User
from app.schemas.workouts import ProgressOverview
from app.services.workouts import progress_for

router = APIRouter(
    prefix="/trainer/clients",
    tags=["trainer: client progress"],
    dependencies=[Depends(require_role(Role.trainer))],
)


@router.get("/{client_id}/progress", response_model=ProgressOverview)
def client_progress(
    client_id: int,
    weeks: int = Query(default=8, ge=4, le=26),
    trainer: User = Depends(require_role(Role.trainer)),
    db: Session = Depends(get_db),
):
    assignment = db.scalar(
        select(TrainerClientAssignment).where(
            TrainerClientAssignment.client_id == client_id,
            TrainerClientAssignment.trainer_id == trainer.id,
        )
    )
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assigned client not found")
    return progress_for(db, client_id, clock.gym_today(), weeks)

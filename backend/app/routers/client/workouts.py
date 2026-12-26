from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.user import Role, User
from app.models.workouts import WorkoutEntry, WorkoutSession
from app.schemas.workouts import WorkoutCreate, WorkoutItem, WorkoutList
from app.services.workouts import workout_item, workouts_for

router = APIRouter(prefix="/client/workouts", tags=["client: workouts"])


@router.get("", response_model=WorkoutList)
def list_workouts(user: User = Depends(require_role(Role.client)), db: Session = Depends(get_db)):
    items = workouts_for(db, user.id)
    total = db.scalar(select(func.count()).select_from(WorkoutSession).where(WorkoutSession.member_id == user.id)) or 0
    return WorkoutList(items=items, total=total)


@router.post("", response_model=WorkoutItem, status_code=201)
def log_workout(
    data: WorkoutCreate,
    user: User = Depends(require_role(Role.client)),
    db: Session = Depends(get_db),
):
    if data.training_date > clock.gym_today():
        raise HTTPException(status_code=422, detail="Workout date cannot be in the future.")

    session = WorkoutSession(member_id=user.id, training_date=data.training_date, notes=data.notes)
    db.add(session)
    db.flush()
    entries = [
        WorkoutEntry(
            session_id=session.id,
            exercise_name=entry.exercise_name,
            sets=entry.sets,
            reps=entry.reps,
            weight_kg=entry.weight_kg,
        )
        for entry in data.entries
    ]
    db.add_all(entries)
    db.commit()
    db.refresh(session)
    for entry in entries:
        db.refresh(entry)
    return workout_item(session, entries)

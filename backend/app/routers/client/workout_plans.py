from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.user import Role, User
from app.models.workout_plans import MemberWorkoutPlan, WorkoutPlan, WorkoutPlanDay, WorkoutPlanExercise
from app.schemas.workout_plans import (
    FollowedWorkoutPlan,
    WorkoutPlanCreate,
    WorkoutPlanDetail,
    WorkoutPlanLibrary,
)
from app.services import workout_plans as plan_service

router = APIRouter(prefix="/client/plans", tags=["client: workout plans"])


@router.get("", response_model=WorkoutPlanLibrary)
def list_plans(user: User = Depends(require_role(Role.client)), db: Session = Depends(get_db)):
    return WorkoutPlanLibrary(items=plan_service.plan_summaries(db, user.id))


@router.post("", response_model=WorkoutPlanDetail, status_code=201)
def create_plan(
    data: WorkoutPlanCreate,
    user: User = Depends(require_role(Role.client)),
    db: Session = Depends(get_db),
):
    plan = WorkoutPlan(
        created_by_id=user.id,
        name=data.name,
        description=data.description,
        goal=data.goal,
        duration_days=data.duration_days,
        is_template=False,
    )
    db.add(plan)
    db.flush()
    for day_data in data.days:
        day = WorkoutPlanDay(
            plan_id=plan.id,
            day_number=day_data.day_number,
            title=day_data.title,
            focus=day_data.focus,
            is_rest_day=day_data.is_rest_day,
            notes=day_data.notes,
        )
        db.add(day)
        db.flush()
        db.add_all([
            WorkoutPlanExercise(
                day_id=day.id,
                order_index=index,
                exercise_name=exercise.exercise_name,
                sets=exercise.sets,
                reps=exercise.reps,
                rest_seconds=exercise.rest_seconds,
                notes=exercise.notes,
            )
            for index, exercise in enumerate(day_data.exercises)
        ])
    db.commit()
    db.refresh(plan)
    return plan_service.plan_detail(db, plan)


@router.get("/following", response_model=FollowedWorkoutPlan | None)
def get_following_plan(user: User = Depends(require_role(Role.client)), db: Session = Depends(get_db)):
    return plan_service.followed_plan(db, user.id, clock.gym_today())


@router.delete("/following")
def stop_following_plan(user: User = Depends(require_role(Role.client)), db: Session = Depends(get_db)):
    following = db.scalar(select(MemberWorkoutPlan).where(MemberWorkoutPlan.member_id == user.id))
    if following is not None:
        db.delete(following)
        db.commit()
    return {"message": "Plan stopped."}


@router.post("/{plan_id}/follow", response_model=FollowedWorkoutPlan)
def follow_plan(
    plan_id: int,
    user: User = Depends(require_role(Role.client)),
    db: Session = Depends(get_db),
):
    plan = plan_service.visible_plan(db, plan_id, user.id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Workout plan not found")
    following = db.scalar(select(MemberWorkoutPlan).where(MemberWorkoutPlan.member_id == user.id))
    if following is None:
        following = MemberWorkoutPlan(member_id=user.id, plan_id=plan.id, started_on=clock.gym_today())
        db.add(following)
    else:
        following.plan_id = plan.id
        following.started_on = clock.gym_today()
    db.commit()
    return plan_service.followed_plan(db, user.id, clock.gym_today())


@router.get("/{plan_id}", response_model=WorkoutPlanDetail)
def get_plan(plan_id: int, user: User = Depends(require_role(Role.client)), db: Session = Depends(get_db)):
    plan = plan_service.visible_plan(db, plan_id, user.id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Workout plan not found")
    return plan_service.plan_detail(db, plan)

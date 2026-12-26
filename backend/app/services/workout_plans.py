from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.workout_plans import MemberWorkoutPlan, WorkoutPlan, WorkoutPlanDay, WorkoutPlanExercise
from app.schemas.workout_plans import (
    FollowedWorkoutPlan,
    PlanDayItem,
    PlanExerciseItem,
    WorkoutPlanDetail,
    WorkoutPlanSummary,
)


def visible_plan(db: Session, plan_id: int, member_id: int) -> WorkoutPlan | None:
    return db.scalar(
        select(WorkoutPlan).where(
            WorkoutPlan.id == plan_id,
            (WorkoutPlan.is_template.is_(True)) | (WorkoutPlan.created_by_id == member_id),
        )
    )


def plan_summaries(db: Session, member_id: int) -> list[WorkoutPlanSummary]:
    plans = db.scalars(
        select(WorkoutPlan)
        .where((WorkoutPlan.is_template.is_(True)) | (WorkoutPlan.created_by_id == member_id))
        .order_by(WorkoutPlan.is_template.desc(), WorkoutPlan.name, WorkoutPlan.id)
    ).all()
    if not plans:
        return []
    plan_ids = [plan.id for plan in plans]
    day_counts = dict(db.execute(
        select(WorkoutPlanDay.plan_id, func.count(WorkoutPlanDay.id))
        .where(WorkoutPlanDay.plan_id.in_(plan_ids))
        .group_by(WorkoutPlanDay.plan_id)
    ).all())
    exercise_counts = dict(db.execute(
        select(WorkoutPlanDay.plan_id, func.count(WorkoutPlanExercise.id))
        .join(WorkoutPlanExercise, WorkoutPlanExercise.day_id == WorkoutPlanDay.id)
        .where(WorkoutPlanDay.plan_id.in_(plan_ids))
        .group_by(WorkoutPlanDay.plan_id)
    ).all())
    return [
        WorkoutPlanSummary(
            id=plan.id,
            name=plan.name,
            description=plan.description,
            goal=plan.goal,
            duration_days=plan.duration_days,
            day_count=day_counts.get(plan.id, 0),
            exercise_count=exercise_counts.get(plan.id, 0),
            is_template=plan.is_template,
            created_at=plan.created_at,
        )
        for plan in plans
    ]


def plan_detail(db: Session, plan: WorkoutPlan) -> WorkoutPlanDetail:
    days = db.scalars(
        select(WorkoutPlanDay)
        .where(WorkoutPlanDay.plan_id == plan.id)
        .order_by(WorkoutPlanDay.day_number, WorkoutPlanDay.id)
    ).all()
    day_ids = [day.id for day in days]
    exercises = db.scalars(
        select(WorkoutPlanExercise)
        .where(WorkoutPlanExercise.day_id.in_(day_ids))
        .order_by(WorkoutPlanExercise.day_id, WorkoutPlanExercise.order_index, WorkoutPlanExercise.id)
    ).all() if day_ids else []
    grouped: dict[int, list[PlanExerciseItem]] = {day.id: [] for day in days}
    for exercise in exercises:
        grouped[exercise.day_id].append(PlanExerciseItem(
            id=exercise.id,
            order_index=exercise.order_index,
            exercise_name=exercise.exercise_name,
            sets=exercise.sets,
            reps=exercise.reps,
            rest_seconds=exercise.rest_seconds,
            notes=exercise.notes,
        ))
    day_items = [PlanDayItem(
        id=day.id,
        day_number=day.day_number,
        title=day.title,
        focus=day.focus,
        is_rest_day=day.is_rest_day,
        notes=day.notes,
        exercises=grouped[day.id],
    ) for day in days]
    return WorkoutPlanDetail(
        id=plan.id,
        name=plan.name,
        description=plan.description,
        goal=plan.goal,
        duration_days=plan.duration_days,
        day_count=len(days),
        exercise_count=len(exercises),
        is_template=plan.is_template,
        created_at=plan.created_at,
        days=day_items,
    )


def followed_plan(db: Session, member_id: int, today: date) -> FollowedWorkoutPlan | None:
    following = db.scalar(select(MemberWorkoutPlan).where(MemberWorkoutPlan.member_id == member_id))
    if following is None:
        return None
    plan = db.get(WorkoutPlan, following.plan_id)
    if plan is None:
        return None
    elapsed = max(0, (today - following.started_on).days)
    completed = elapsed >= plan.duration_days
    current_day = min(elapsed + 1, plan.duration_days)
    return FollowedWorkoutPlan(
        started_on=following.started_on,
        current_day=current_day,
        completed=completed,
        plan=plan_detail(db, plan),
    )

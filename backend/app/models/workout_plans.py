from datetime import date, datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class WorkoutPlan(Base):
    __tablename__ = "workout_plans"
    __table_args__ = (Index("ix_workout_plans_visibility", "is_template", "created_by_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    goal: Mapped[str] = mapped_column(String(100), default="General strength")
    duration_days: Mapped[int] = mapped_column(Integer)
    is_template: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now)


class WorkoutPlanDay(Base):
    __tablename__ = "workout_plan_days"
    __table_args__ = (
        UniqueConstraint("plan_id", "day_number", name="uq_workout_plan_day_number"),
        Index("ix_workout_plan_days_plan_day", "plan_id", "day_number"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("workout_plans.id", ondelete="CASCADE"), index=True)
    day_number: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(100))
    focus: Mapped[str] = mapped_column(String(120), default="")
    is_rest_day: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(Text, default="")


class WorkoutPlanExercise(Base):
    __tablename__ = "workout_plan_exercises"
    __table_args__ = (Index("ix_workout_plan_exercises_day_order", "day_id", "order_index"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    day_id: Mapped[int] = mapped_column(ForeignKey("workout_plan_days.id", ondelete="CASCADE"), index=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    exercise_name: Mapped[str] = mapped_column(String(100))
    sets: Mapped[int] = mapped_column(Integer)
    reps: Mapped[str] = mapped_column(String(30))
    rest_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str] = mapped_column(String(250), default="")


class MemberWorkoutPlan(Base):
    __tablename__ = "member_workout_plans"
    __table_args__ = (UniqueConstraint("member_id", name="uq_member_active_workout_plan"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("workout_plans.id"), index=True)
    started_on: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now)

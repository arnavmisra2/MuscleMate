from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, Field, field_validator, model_validator


class PlanExerciseCreate(BaseModel):
    exercise_name: str = Field(min_length=1, max_length=100)
    sets: int = Field(ge=1, le=30)
    reps: str = Field(min_length=1, max_length=30)
    rest_seconds: int | None = Field(default=None, ge=0, le=900)
    notes: str = Field(default="", max_length=250)

    @field_validator("exercise_name", "reps")
    @classmethod
    def trim_required_text(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("This field cannot be blank.")
        return value

    @field_validator("notes")
    @classmethod
    def trim_notes(cls, value: str) -> str:
        return value.strip()


class PlanDayCreate(BaseModel):
    day_number: int = Field(ge=1, le=365)
    title: str = Field(min_length=2, max_length=100)
    focus: str = Field(default="", max_length=120)
    is_rest_day: bool = False
    notes: str = Field(default="", max_length=1000)
    exercises: Annotated[list[PlanExerciseCreate], Field(max_length=30)] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def trim_title(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("Enter a day title.")
        return value


class WorkoutPlanCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=2000)
    goal: str = Field(default="General strength", min_length=2, max_length=100)
    duration_days: int = Field(ge=1, le=365)
    days: Annotated[list[PlanDayCreate], Field(min_length=1, max_length=365)]

    @field_validator("name", "goal")
    @classmethod
    def trim_required_text(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("This field cannot be blank.")
        return value

    @field_validator("description")
    @classmethod
    def trim_description(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def validate_plan_days(self):
        day_numbers = [day.day_number for day in self.days]
        if len(day_numbers) != len(set(day_numbers)):
            raise ValueError("Each plan day number must be unique.")
        if max(day_numbers) > self.duration_days:
            raise ValueError("A plan day cannot exceed the plan duration.")
        return self


class PlanExerciseItem(BaseModel):
    id: int
    order_index: int
    exercise_name: str
    sets: int
    reps: str
    rest_seconds: int | None
    notes: str


class PlanDayItem(BaseModel):
    id: int
    day_number: int
    title: str
    focus: str
    is_rest_day: bool
    notes: str
    exercises: list[PlanExerciseItem]


class WorkoutPlanSummary(BaseModel):
    id: int
    name: str
    description: str
    goal: str
    duration_days: int
    day_count: int
    exercise_count: int
    is_template: bool
    created_at: datetime


class WorkoutPlanDetail(WorkoutPlanSummary):
    days: list[PlanDayItem]


class WorkoutPlanLibrary(BaseModel):
    items: list[WorkoutPlanSummary]


class FollowedWorkoutPlan(BaseModel):
    started_on: date
    current_day: int
    completed: bool
    plan: WorkoutPlanDetail

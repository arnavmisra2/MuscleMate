from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, Field, field_validator


class WorkoutEntryCreate(BaseModel):
    exercise_name: str = Field(min_length=1, max_length=100)
    sets: int = Field(ge=1, le=30)
    reps: int = Field(ge=1, le=100)
    weight_kg: float = Field(ge=0, le=1000)

    @field_validator("exercise_name")
    @classmethod
    def clean_exercise_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("Enter an exercise name.")
        return value


class WorkoutCreate(BaseModel):
    training_date: date
    notes: str = Field(default="", max_length=500)
    entries: Annotated[list[WorkoutEntryCreate], Field(min_length=1, max_length=30)]

    @field_validator("notes")
    @classmethod
    def trim_notes(cls, value: str) -> str:
        return value.strip()


class WorkoutEntryItem(BaseModel):
    id: int
    exercise_name: str
    sets: int
    reps: int
    weight_kg: float
    volume_kg: float
    estimated_1rm_kg: float


class WorkoutItem(BaseModel):
    id: int
    training_date: date
    notes: str
    created_at: datetime
    total_volume_kg: float
    entries: list[WorkoutEntryItem]


class WorkoutList(BaseModel):
    items: list[WorkoutItem]
    total: int


class WeeklyVolume(BaseModel):
    week_start: date
    total_volume_kg: float
    workout_count: int


class PersonalRecord(BaseModel):
    exercise_name: str
    estimated_1rm_kg: float
    weight_kg: float
    reps: int
    sets: int
    achieved_on: date


class ProgressOverview(BaseModel):
    weeks: int
    total_workouts: int
    weekly_volume: list[WeeklyVolume]
    personal_records: list[PersonalRecord]
    recent_workouts: list[WorkoutItem]

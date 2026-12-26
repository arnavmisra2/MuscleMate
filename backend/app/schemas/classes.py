from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ClassCreate(BaseModel):
    title: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=500)
    starts_at: datetime
    duration_minutes: int = Field(ge=15, le=240)
    capacity: int = Field(ge=1, le=100)
    location: str = Field(default="Main studio", min_length=2, max_length=100)
    trainer_id: int | None = Field(default=None, gt=0)


class ClassTrainerUpdate(BaseModel):
    trainer_id: int | None = Field(default=None, gt=0)


class ClassItem(BaseModel):
    id: int
    title: str
    description: str
    starts_at: datetime
    duration_minutes: int
    capacity: int
    location: str
    trainer_id: int | None
    trainer_name: str | None
    status: Literal["scheduled", "cancelled"]
    booked_count: int
    waitlist_count: int
    booking_status: Literal["booked", "waitlisted"] | None = None
    waitlist_position: int | None = None


class ClassList(BaseModel):
    items: list[ClassItem]


class ClassRosterItem(BaseModel):
    member_id: int
    name: str
    email: str
    status: Literal["booked", "waitlisted"]
    waitlist_position: int | None


class ClassRoster(BaseModel):
    gym_class: ClassItem
    members: list[ClassRosterItem]


class ClassActionResult(BaseModel):
    message: str
    promoted_member_name: str | None = None

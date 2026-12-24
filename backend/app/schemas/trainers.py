from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.user import UserRegister


class TrainerCreate(UserRegister):
    pass


class TrainerChoice(BaseModel):
    id: int
    name: str
    email: str


class OwnerTrainerRow(TrainerChoice):
    created_at: datetime
    client_count: int


class OwnerTrainerList(BaseModel):
    items: list[OwnerTrainerRow]


class ClientTrainerPage(BaseModel):
    current: TrainerChoice | None
    trainers: list[TrainerChoice]


class ChooseTrainer(BaseModel):
    trainer_id: int = Field(gt=0)


class TrainerClientRow(BaseModel):
    id: int
    name: str
    email: str
    joined: datetime
    membership_status: Literal["active", "upcoming", "expired", "none"]
    plan_name: str | None
    ends_on: date | None


class TrainerClientList(BaseModel):
    client_count: int
    active_memberships: int
    clients: list[TrainerClientRow]


class TrainerAssignmentResult(BaseModel):
    message: str
    current: TrainerChoice | None

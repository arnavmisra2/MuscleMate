from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


class MembershipOut(BaseModel):
    id: int
    plan_name: str
    price: int
    start_date: date
    end_date: date
    status: Literal["active", "upcoming", "expired", "cancelled"]
    payment_status: Literal["paid", "unpaid"]
    paid_amount: int
    due_amount: int


class MemberRow(BaseModel):
    id: int
    name: str
    email: str
    joined: datetime
    status: Literal["active", "upcoming", "expired", "none"]
    plan_name: str | None
    ends_on: date | None
    payment_status: Literal["paid", "unpaid"] | None
    paid_amount: int | None
    due_amount: int | None


class MemberList(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[MemberRow]


class MemberDetail(BaseModel):
    id: int
    name: str
    email: str
    joined: datetime
    status: Literal["active", "upcoming", "expired", "none"]
    memberships: list[MembershipOut]


class AssignPlan(BaseModel):
    plan_id: int

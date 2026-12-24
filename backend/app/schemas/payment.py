from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

PaymentMethod = Literal["cash", "card", "upi"]


class PaymentCreate(BaseModel):
    membership_id: int = Field(gt=0)
    amount: int = Field(ge=1, le=1_000_000)
    method: PaymentMethod
    paid_on: date
    note: str = Field(default="", max_length=255)


class PaymentRow(BaseModel):
    id: int
    membership_id: int
    member_id: int
    member_name: str
    member_email: str
    plan_name: str
    amount: int
    method: PaymentMethod
    paid_on: date
    note: str
    created_at: datetime


class PaymentPage(BaseModel):
    month: str
    today: date
    month_total: int
    total_count: int
    limit: int
    offset: int
    items: list[PaymentRow]


class PaymentDueMembership(BaseModel):
    membership_id: int
    member_id: int
    member_name: str
    member_email: str
    plan_name: str
    price: int
    paid_amount: int
    due_amount: int
    start_date: date
    end_date: date


class PaymentDues(BaseModel):
    today: date
    items: list[PaymentDueMembership]

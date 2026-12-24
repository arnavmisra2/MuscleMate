from datetime import date
from typing import Literal

from pydantic import BaseModel


class ClientMembershipItem(BaseModel):
    id: int
    plan_name: str
    price: int
    start_date: date
    end_date: date
    status: Literal["active", "upcoming", "expired", "cancelled"]
    days_remaining: int | None


class ClientMembershipPage(BaseModel):
    today: date
    current: ClientMembershipItem | None
    memberships: list[ClientMembershipItem]

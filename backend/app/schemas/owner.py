from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RecentClient(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    created_at: datetime


class OwnerSummary(BaseModel):
    clients: int
    trainers: int
    new_clients_7d: int
    active_memberships: int
    check_ins_today: int
    revenue_this_month: int
    recent_clients: list[RecentClient]

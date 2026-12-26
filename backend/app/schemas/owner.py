from datetime import date, datetime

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


class AnalyticsDay(BaseModel):
    day: date
    attendance_visits: int
    revenue: int


class OwnerAnalytics(BaseModel):
    month: str
    new_members: int
    active_members_at_month_end: int
    revenue_collected: int
    attendance_visits: int
    unique_attendees: int
    classes_scheduled: int
    class_bookings: int
    class_waitlist: int
    class_capacity: int
    class_fill_percent: float
    daily: list[AnalyticsDay]

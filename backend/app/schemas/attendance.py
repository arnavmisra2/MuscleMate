from datetime import date, datetime

from pydantic import BaseModel, Field


class ClientQrCode(BaseModel):
    token: str
    expires_at: datetime
    svg: str


class AttendanceCheckInRequest(BaseModel):
    token: str = Field(min_length=1, max_length=1000)


class AttendanceItem(BaseModel):
    id: int
    member_id: int
    member_name: str
    member_email: str
    membership_id: int
    plan_name: str
    checked_in_on: date
    checked_in_at: datetime


class AttendancePage(BaseModel):
    date: date
    total: int
    items: list[AttendanceItem]

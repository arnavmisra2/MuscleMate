from datetime import date

from pydantic import BaseModel


class ClientAttendanceMonth(BaseModel):
    month: str
    total_checkins: int
    attended_days: list[date]

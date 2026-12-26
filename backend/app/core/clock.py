"""The gym's idea of 'today'.

Memberships run on calendar days, so the day boundary must follow the gym's
own timezone, not the server's. Set GYM_TIMEZONE in .env (for example
GYM_TIMEZONE=Asia/Kolkata). If it is empty, the computer's local date is used.
"""
import os
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core import config  # noqa: F401  (importing it loads the .env file)


def gym_today() -> date:
    name = os.getenv("GYM_TIMEZONE", "").strip()
    if not name:
        return date.today()
    try:
        return datetime.now(ZoneInfo(name)).date()
    except ZoneInfoNotFoundError:
        raise RuntimeError(
            f"GYM_TIMEZONE '{name}' is not a valid timezone. "
            "Use a name like Asia/Kolkata, and run: pip install tzdata"
        )


def gym_now() -> datetime:
    """Return the gym's current local wall-clock time for class scheduling."""
    name = os.getenv("GYM_TIMEZONE", "").strip()
    if not name:
        return datetime.now()
    try:
        return datetime.now(ZoneInfo(name)).replace(tzinfo=None)
    except ZoneInfoNotFoundError:
        raise RuntimeError(
            f"GYM_TIMEZONE '{name}' is not a valid timezone. "
            "Use a name like Asia/Kolkata, and run: pip install tzdata"
        )


def gym_day_start_utc(day: date) -> datetime:
    """Return a gym-local calendar day's midnight as a naive UTC datetime."""
    name = os.getenv("GYM_TIMEZONE", "").strip()
    if name:
        try:
            local = datetime.combine(day, time.min, tzinfo=ZoneInfo(name))
        except ZoneInfoNotFoundError:
            raise RuntimeError(
                f"GYM_TIMEZONE '{name}' is not a valid timezone. "
                "Use a name like Asia/Kolkata, and run: pip install tzdata"
            ) from None
    else:
        local = datetime.combine(day, time.min).astimezone()
    return local.astimezone(timezone.utc).replace(tzinfo=None)

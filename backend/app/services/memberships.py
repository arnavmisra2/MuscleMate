"""Membership rules, kept apart from the web routes so they are easy to test."""
from datetime import date, timedelta
from typing import Iterable

from app.models.membership import Membership


def end_date_for(start: date, duration_days: int) -> date:
    # A 30-day plan starting on the 1st runs through the 30th (both days included).
    return start + timedelta(days=duration_days - 1)


def status_of(m: Membership, today: date) -> str:
    if m.cancelled_at is not None:
        return "cancelled"
    if today < m.start_date:
        return "upcoming"
    if today > m.end_date:
        return "expired"
    return "active"


def member_status(memberships: Iterable[Membership], today: date):
    """Returns (status, the membership to show) for one member."""
    live = [m for m in memberships if m.cancelled_at is None]
    active = [m for m in live if m.start_date <= today <= m.end_date]
    if active:
        return "active", max(active, key=lambda m: m.end_date)
    upcoming = [m for m in live if m.start_date > today]
    if upcoming:
        return "upcoming", min(upcoming, key=lambda m: m.start_date)
    if live:
        return "expired", max(live, key=lambda m: m.end_date)
    return "none", None


def next_start_date(memberships: Iterable[Membership], today: date) -> date:
    """A new plan starts today, or the day after the member's current cover ends."""
    ends = [m.end_date for m in memberships if m.cancelled_at is None and m.end_date >= today]
    return max(today, max(ends) + timedelta(days=1)) if ends else today

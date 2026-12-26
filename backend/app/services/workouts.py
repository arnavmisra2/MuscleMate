from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.workouts import WorkoutEntry, WorkoutSession
from app.schemas.workouts import ProgressOverview, WorkoutEntryItem, WorkoutItem, WeeklyVolume, PersonalRecord


def estimated_1rm(weight_kg: float, reps: int) -> float:
    """Epley estimate, rounded to one decimal place for display."""
    return round(weight_kg * (1 + reps / 30), 1)


def entry_item(entry: WorkoutEntry) -> WorkoutEntryItem:
    return WorkoutEntryItem(
        id=entry.id,
        exercise_name=entry.exercise_name,
        sets=entry.sets,
        reps=entry.reps,
        weight_kg=round(entry.weight_kg, 1),
        volume_kg=round(entry.weight_kg * entry.reps * entry.sets, 1),
        estimated_1rm_kg=estimated_1rm(entry.weight_kg, entry.reps),
    )


def workout_item(session: WorkoutSession, entries: list[WorkoutEntry]) -> WorkoutItem:
    items = [entry_item(entry) for entry in entries]
    return WorkoutItem(
        id=session.id,
        training_date=session.training_date,
        notes=session.notes,
        created_at=session.created_at,
        total_volume_kg=round(sum(item.volume_kg for item in items), 1),
        entries=items,
    )


def workouts_for(db: Session, member_id: int, limit: int = 40) -> list[WorkoutItem]:
    sessions = db.scalars(
        select(WorkoutSession)
        .where(WorkoutSession.member_id == member_id)
        .order_by(WorkoutSession.training_date.desc(), WorkoutSession.id.desc())
        .limit(limit)
    ).all()
    if not sessions:
        return []
    entries = db.scalars(
        select(WorkoutEntry)
        .where(WorkoutEntry.session_id.in_([session.id for session in sessions]))
        .order_by(WorkoutEntry.id)
    ).all()
    grouped: dict[int, list[WorkoutEntry]] = {session.id: [] for session in sessions}
    for entry in entries:
        grouped[entry.session_id].append(entry)
    return [workout_item(session, grouped[session.id]) for session in sessions]


def progress_for(db: Session, member_id: int, today: date, weeks: int) -> ProgressOverview:
    sessions = db.scalars(
        select(WorkoutSession)
        .where(WorkoutSession.member_id == member_id)
        .order_by(WorkoutSession.training_date.desc(), WorkoutSession.id.desc())
    ).all()
    session_ids = [session.id for session in sessions]
    entries = db.scalars(
        select(WorkoutEntry)
        .where(WorkoutEntry.session_id.in_(session_ids))
        .order_by(WorkoutEntry.id)
    ).all() if session_ids else []
    sessions_by_id = {session.id: session for session in sessions}

    current_week = today - timedelta(days=today.weekday())
    first_week = current_week - timedelta(weeks=weeks - 1)
    volume_by_week: dict[date, float] = {}
    workouts_by_week: dict[date, set[int]] = {}
    for session in sessions:
        if first_week <= session.training_date <= today:
            week_start = session.training_date - timedelta(days=session.training_date.weekday())
            volume_by_week.setdefault(week_start, 0.0)
            workouts_by_week.setdefault(week_start, set()).add(session.id)
    for entry in entries:
        session = sessions_by_id[entry.session_id]
        if first_week <= session.training_date <= today:
            week_start = session.training_date - timedelta(days=session.training_date.weekday())
            volume_by_week[week_start] = volume_by_week.get(week_start, 0.0) + entry.weight_kg * entry.reps * entry.sets

    weekly = [
        WeeklyVolume(
            week_start=first_week + timedelta(weeks=index),
            total_volume_kg=round(volume_by_week.get(first_week + timedelta(weeks=index), 0.0), 1),
            workout_count=len(workouts_by_week.get(first_week + timedelta(weeks=index), set())),
        )
        for index in range(weeks)
    ]

    best: dict[str, tuple[float, WorkoutEntry, WorkoutSession]] = {}
    for entry in entries:
        session = sessions_by_id[entry.session_id]
        key = entry.exercise_name.casefold().strip()
        estimate = estimated_1rm(entry.weight_kg, entry.reps)
        current = best.get(key)
        if current is None or estimate > current[0] or (
            estimate == current[0] and (session.training_date, session.id) > (current[2].training_date, current[2].id)
        ):
            best[key] = (estimate, entry, session)
    records = [
        PersonalRecord(
            exercise_name=entry.exercise_name,
            estimated_1rm_kg=estimate,
            weight_kg=round(entry.weight_kg, 1),
            reps=entry.reps,
            sets=entry.sets,
            achieved_on=session.training_date,
        )
        for estimate, entry, session in best.values()
    ]
    records.sort(key=lambda item: (-item.estimated_1rm_kg, item.exercise_name.casefold()))

    recent = workouts_for(db, member_id, limit=8)
    return ProgressOverview(
        weeks=weeks,
        total_workouts=len(sessions),
        weekly_volume=weekly,
        personal_records=records,
        recent_workouts=recent,
    )

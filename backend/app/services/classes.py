from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.classes import ClassEnrollment, GymClass


ACTIVE_ENROLLMENT_STATUSES = ("booked", "waitlisted")


def enrollments_for(db: Session, class_id: int) -> list[ClassEnrollment]:
    return db.scalars(
        select(ClassEnrollment)
        .where(ClassEnrollment.class_id == class_id, ClassEnrollment.status.in_(ACTIVE_ENROLLMENT_STATUSES))
        .order_by(ClassEnrollment.created_at, ClassEnrollment.id)
    ).all()


def waitlist_position(enrollments: list[ClassEnrollment], enrollment_id: int) -> int | None:
    waiting = [item.id for item in enrollments if item.status == "waitlisted"]
    try:
        return waiting.index(enrollment_id) + 1
    except ValueError:
        return None


def class_counts(enrollments: list[ClassEnrollment]) -> tuple[int, int]:
    booked = sum(item.status == "booked" for item in enrollments)
    waiting = sum(item.status == "waitlisted" for item in enrollments)
    return booked, waiting


def item_for(
    gym_class: GymClass,
    enrollments: list[ClassEnrollment],
    member_id: int | None = None,
    trainer_name: str | None = None,
) -> dict:
    booked_count, waitlist_count = class_counts(enrollments)
    member_enrollment = next((item for item in enrollments if item.member_id == member_id), None) if member_id else None
    return {
        "id": gym_class.id,
        "title": gym_class.title,
        "description": gym_class.description,
        "starts_at": gym_class.starts_at,
        "duration_minutes": gym_class.duration_minutes,
        "capacity": gym_class.capacity,
        "location": gym_class.location,
        "trainer_id": gym_class.trainer_id,
        "trainer_name": trainer_name,
        "status": gym_class.status,
        "booked_count": booked_count,
        "waitlist_count": waitlist_count,
        "booking_status": member_enrollment.status if member_enrollment else None,
        "waitlist_position": (
            waitlist_position(enrollments, member_enrollment.id)
            if member_enrollment and member_enrollment.status == "waitlisted"
            else None
        ),
    }

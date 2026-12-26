from datetime import date, datetime, timedelta

from app.core import clock
from app.models.attendance import Attendance
from app.models.classes import ClassEnrollment, GymClass
from app.models.membership import Membership, MembershipPlan
from app.models.payment import Payment
from app.models.user import User


def test_owner_analytics_reports_monthly_membership_payment_attendance_and_class_data(ctx):
    with ctx.Session() as db:
        users = {user.email: user for user in db.query(User).all()}
        for user in users.values():
            user.created_at = datetime(2026, 11, 15, 12, 0)
        users["asha@example.com"].created_at = clock.gym_day_start_utc(date(2026, 12, 14)) + timedelta(hours=12)

        plan = MembershipPlan(name="Analytics Annual", duration_days=365, price=1800)
        db.add(plan)
        db.flush()
        membership = Membership(
            member_id=users["asha@example.com"].id,
            plan_id=plan.id,
            plan_name=plan.name,
            price=plan.price,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
        )
        db.add(membership)
        db.flush()
        db.add_all([
            Payment(membership_id=membership.id, amount=550, method="cash", paid_on=date(2026, 12, 3)),
            Payment(membership_id=membership.id, amount=200, method="upi", paid_on=date(2026, 12, 8)),
            Attendance(
                member_id=users["asha@example.com"].id,
                membership_id=membership.id,
                checked_in_by_id=users["owner@example.com"].id,
                checked_in_on=date(2026, 12, 5),
            ),
            Attendance(
                member_id=users["asha@example.com"].id,
                membership_id=membership.id,
                checked_in_by_id=users["owner@example.com"].id,
                checked_in_on=date(2026, 12, 10),
            ),
        ])
        gym_class = GymClass(
            title="December strength",
            starts_at=datetime(2026, 12, 15, 18, 0),
            duration_minutes=60,
            capacity=4,
            created_by_id=users["owner@example.com"].id,
            trainer_id=users["trainer@example.com"].id,
        )
        db.add(gym_class)
        db.flush()
        db.add_all([
            ClassEnrollment(class_id=gym_class.id, member_id=users["asha@example.com"].id, status="booked"),
            ClassEnrollment(class_id=gym_class.id, member_id=users["rohan@example.com"].id, status="waitlisted"),
        ])
        db.commit()

    response = ctx.client.get("/owner/analytics?month=2026-12", headers=ctx.owner)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["new_members"] == 1
    assert data["active_members_at_month_end"] == 1
    assert data["revenue_collected"] == 750
    assert data["attendance_visits"] == 2
    assert data["unique_attendees"] == 1
    assert data["classes_scheduled"] == 1
    assert data["class_bookings"] == 1
    assert data["class_waitlist"] == 1
    assert data["class_capacity"] == 4
    assert data["class_fill_percent"] == 25.0
    assert len(data["daily"]) == 31


def test_owner_analytics_requires_owner_and_valid_month(ctx):
    assert ctx.client.get("/owner/analytics").status_code == 401
    assert ctx.client.get("/owner/analytics", headers=ctx.asha).status_code == 403
    assert ctx.client.get("/owner/analytics?month=2026-13", headers=ctx.owner).status_code == 422

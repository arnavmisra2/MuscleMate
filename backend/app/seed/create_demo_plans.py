"""DEVELOPMENT ONLY: sample plans, plus a membership for the demo client."""
from sqlalchemy import func, select

from app import models  # noqa: F401
from app.core import clock
from app.database import Base, SessionLocal, engine
from app.models.membership import Membership, MembershipPlan
from app.models.user import User
from app.services.memberships import end_date_for

PLANS = [
    ("Monthly", "Gym access, QR check-in and class booking", 30, 999),
    ("Quarterly", "Everything in Monthly, plus a monthly coach review", 90, 2699),
    ("Yearly", "Everything in Quarterly, plus priority class booking", 365, 9999),
]


def main():
    Base.metadata.create_all(bind=engine)
    today = clock.gym_today()
    with SessionLocal() as db:
        for name, description, days, price in PLANS:
            if db.scalar(select(MembershipPlan.id).where(func.lower(MembershipPlan.name) == name.lower())):
                print(f"Skipped plan (already exists): {name}")
                continue
            db.add(MembershipPlan(name=name, description=description, duration_days=days, price=price))
            print(f"Created plan: {name}")
        db.commit()

        client = db.scalar(select(User).where(User.email == "client@musclemate.test"))
        monthly = db.scalar(select(MembershipPlan).where(MembershipPlan.name == "Monthly"))
        if client and monthly and not db.scalar(select(Membership.id).where(Membership.member_id == client.id)):
            db.add(Membership(
                member_id=client.id, plan_id=monthly.id, plan_name=monthly.name, price=monthly.price,
                start_date=today, end_date=end_date_for(today, monthly.duration_days),
            ))
            db.commit()
            print("Gave the demo client a Monthly membership")


if __name__ == "__main__":
    main()

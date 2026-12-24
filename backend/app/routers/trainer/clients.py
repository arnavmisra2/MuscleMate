from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.classes import TrainerClientAssignment
from app.models.membership import Membership
from app.models.user import Role, User
from app.schemas.trainers import TrainerClientList, TrainerClientRow
from app.services import memberships as membership_rules

router = APIRouter(
    prefix="/trainer",
    tags=["trainer"],
    dependencies=[Depends(require_role(Role.trainer))],
)


@router.get("/clients", response_model=TrainerClientList)
def my_clients(user: User = Depends(require_role(Role.trainer)), db: Session = Depends(get_db)):
    assignments = db.scalars(
        select(TrainerClientAssignment)
        .where(TrainerClientAssignment.trainer_id == user.id)
        .order_by(TrainerClientAssignment.assigned_at, TrainerClientAssignment.id)
    ).all()
    clients = db.scalars(
        select(User).where(User.id.in_([item.client_id for item in assignments])).order_by(User.name, User.id)
    ).all() if assignments else []
    all_memberships = db.scalars(
        select(Membership).where(Membership.member_id.in_([client.id for client in clients]))
    ).all() if clients else []
    grouped: dict[int, list[Membership]] = {client.id: [] for client in clients}
    for membership in all_memberships:
        grouped[membership.member_id].append(membership)

    today = clock.gym_today()
    rows = []
    active_count = 0
    for client in clients:
        status, membership = membership_rules.member_status(grouped[client.id], today)
        if status == "active":
            active_count += 1
        rows.append(TrainerClientRow(
            id=client.id,
            name=client.name,
            email=client.email,
            joined=client.created_at,
            membership_status=status,
            plan_name=membership.plan_name if membership else None,
            ends_on=membership.end_date if membership else None,
        ))
    return TrainerClientList(client_count=len(rows), active_memberships=active_count, clients=rows)

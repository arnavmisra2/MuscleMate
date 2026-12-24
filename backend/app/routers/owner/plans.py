from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.database import get_db
from app.models.membership import MembershipPlan
from app.models.user import Role
from app.schemas.plan import PlanCreate, PlanOut, PlanUpdate

router = APIRouter(
    prefix="/owner/plans",
    tags=["owner: plans"],
    dependencies=[Depends(require_role(Role.owner))],
)


def _name_taken(db: Session, name: str, exclude_id: int | None = None) -> bool:
    query = select(MembershipPlan.id).where(func.lower(MembershipPlan.name) == name.lower())
    if exclude_id is not None:
        query = query.where(MembershipPlan.id != exclude_id)
    return db.scalar(query) is not None


@router.get("", response_model=list[PlanOut])
def list_plans(include_inactive: bool = True, db: Session = Depends(get_db)):
    query = select(MembershipPlan).order_by(MembershipPlan.is_active.desc(), MembershipPlan.price, MembershipPlan.id)
    if not include_inactive:
        query = query.where(MembershipPlan.is_active.is_(True))
    return db.scalars(query).all()


@router.post("", response_model=PlanOut, status_code=201)
def create_plan(data: PlanCreate, db: Session = Depends(get_db)):
    if _name_taken(db, data.name):
        raise HTTPException(status_code=400, detail="A plan with this name already exists")
    plan = MembershipPlan(**data.model_dump())
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@router.patch("/{plan_id}", response_model=PlanOut)
def update_plan(plan_id: int, data: PlanUpdate, db: Session = Depends(get_db)):
    plan = db.get(MembershipPlan, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")

    changes = data.model_dump(exclude_unset=True)
    # An explicit null would try to blank a required column.
    if any(changes.get(k) is None for k in ("name", "description", "duration_days", "price", "is_active") if k in changes):
        raise HTTPException(status_code=422, detail="Fields cannot be empty")
    if "name" in changes and _name_taken(db, changes["name"], exclude_id=plan.id):
        raise HTTPException(status_code=400, detail="A plan with this name already exists")

    for key, value in changes.items():
        setattr(plan, key, value)
    db.commit()
    db.refresh(plan)
    return plan

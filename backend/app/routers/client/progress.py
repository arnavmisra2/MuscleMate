from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core import clock
from app.core.deps import require_role
from app.database import get_db
from app.models.user import Role, User
from app.schemas.workouts import ProgressOverview
from app.services.workouts import progress_for

router = APIRouter(prefix="/client/progress", tags=["client: progress"])


@router.get("", response_model=ProgressOverview)
def my_progress(
    weeks: int = Query(default=8, ge=4, le=26),
    user: User = Depends(require_role(Role.client)),
    db: Session = Depends(get_db),
):
    return progress_for(db, user.id, clock.gym_today(), weeks)

from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from app.routers.owner import dashboard as owner_dashboard
from app.routers.owner import members as owner_members
from app.routers.owner import payments as owner_payments
from app.routers.owner import plans as owner_plans
from app.routers.owner import attendance as owner_attendance
from app.routers.owner import classes as owner_classes
from app.routers.owner import trainers as owner_trainers
from app.routers.client import membership as client_membership
from app.routers.client import qr as client_qr
from app.routers.client import attendance as client_attendance
from app.routers.client import classes as client_classes
from app.routers.client import trainer as client_trainer
from app.routers.client import workouts as client_workouts
from app.routers.client import progress as client_progress
from app.routers.client import workout_plans as client_workout_plans
from app.routers.client import nutrition as client_nutrition
from app.routers.trainer import clients as trainer_clients
from app.routers.trainer import progress as trainer_progress
from app import models  # noqa: F401
from app.core.deps import require_role
from app.database import Base, SessionLocal, engine
from app.seed.nutrition_foods import seed_default_foods
from app.models.user import Role, User
from app.routers import auth

# Temporary: replaced by Alembic migrations in week 4.
Base.metadata.create_all(bind=engine)
with SessionLocal() as db:
    seed_default_foods(db)

app = FastAPI(title="MuscleMate")
app.include_router(auth.router)
app.include_router(owner_dashboard.router)
app.include_router(owner_members.router)
app.include_router(owner_payments.router)
app.include_router(owner_plans.router)
app.include_router(client_membership.router)
app.include_router(client_qr.router)
app.include_router(client_attendance.router)
app.include_router(owner_attendance.router)
app.include_router(owner_classes.router)
app.include_router(client_classes.router)
app.include_router(owner_trainers.router)
app.include_router(client_trainer.router)
app.include_router(trainer_clients.router)
app.include_router(client_workouts.router)
app.include_router(client_progress.router)
app.include_router(client_workout_plans.router)
app.include_router(client_nutrition.router)
app.include_router(trainer_progress.router)

# Serve the frontend folder at /web
FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/web", StaticFiles(directory=FRONTEND_DIR, html=True), name="web")


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/web/public/index.html")


@app.get("/health")
def health():
    return {"message": "MuscleMate is running"}

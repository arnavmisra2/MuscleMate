from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from app.routers.owner import dashboard as owner_dashboard
from app.routers.owner import members as owner_members
from app.routers.owner import payments as owner_payments
from app.routers.owner import plans as owner_plans
from app.routers.owner import attendance as owner_attendance
from app.routers.owner import classes as owner_classes
from app.routers.owner import trainers as owner_trainers
from app.routers.owner import analytics as owner_analytics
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
from app.routers.trainer import classes as trainer_classes
from app import models  # noqa: F401
from app.core.config import settings
from app.database import Base, SessionLocal, engine
from app.seed.nutrition_foods import seed_default_foods
from app.routers import auth


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Convenient for local development. Deployments should run Alembic and set
    # AUTO_CREATE_SCHEMA=false so application startup never changes the schema.
    if settings.AUTO_CREATE_SCHEMA:
        Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_default_foods(db)
    yield


app = FastAPI(title="MuscleMate", lifespan=lifespan)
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
app.include_router(owner_analytics.router)
app.include_router(client_classes.router)
app.include_router(owner_trainers.router)
app.include_router(client_trainer.router)
app.include_router(trainer_clients.router)
app.include_router(client_workouts.router)
app.include_router(client_progress.router)
app.include_router(client_workout_plans.router)
app.include_router(client_nutrition.router)
app.include_router(trainer_progress.router)
app.include_router(trainer_classes.router)

# Serve the frontend folder at /web
FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/web", StaticFiles(directory=FRONTEND_DIR, html=True), name="web")


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/web/public/index.html")


@app.get("/health")
def health():
    return {"message": "MuscleMate is running"}

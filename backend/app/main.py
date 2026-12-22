from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from app.routers.owner import dashboard as owner_dashboard
from app import models  # noqa: F401
from app.core.deps import require_role
from app.database import Base, engine
from app.models.user import Role, User
from app.routers import auth

# Temporary: replaced by Alembic migrations in week 4.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="MuscleMate")
app.include_router(auth.router)
app.include_router(owner_dashboard.router)

# Serve the frontend folder at /web
FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/web", StaticFiles(directory=FRONTEND_DIR, html=True), name="web")


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/web/public/index.html")


@app.get("/health")
def health():
    return {"message": "MuscleMate is running"}
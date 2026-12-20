from fastapi import FastAPI

from app.database import Base, engine
from app import models  # noqa: F401

# Creates the tables if they don't exist yet.
# We'll replace this with Alembic migrations in week 4.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="MuscleMate")


@app.get("/")
def home():
    return {"message": "MuscleMate is running"}
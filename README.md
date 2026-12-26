# MuscleMate

MuscleMate is a gym management and fitness platform with owner, trainer, and member experiences. The current backend provides authentication, memberships, plans, owner-recorded payments, attendance, class booking and trainer rosters, workouts, workout plans, progress, nutrition, and owner analytics. The AI assistant and payment-provider verification remain planned.

## Backend quick start (PowerShell)

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Generate a signing key with `python -c "import secrets; print(secrets.token_hex(32))"`, then put the result in `SECRET_KEY` in `backend/.env`. For local development, `AUTO_CREATE_SCHEMA=true` creates tables on app startup. Start the API from the `backend` directory:

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Create the first owner from the `backend` directory with `python -m app.seed.create_owner`. This prompts for the owner's credentials and refuses to create a second owner. Public registration always creates member accounts.

## Database migrations

A clean database can be created from the checked-in Alembic revision:

```powershell
cd backend
alembic upgrade head
```

For a deployed app, set `AUTO_CREATE_SCHEMA=false`, run `alembic upgrade head` before starting Uvicorn, and use a durable database URL. SQLite is the local default; PostgreSQL URLs using `postgresql+psycopg://` are supported.

Existing databases created by the old startup `create_all` behavior have no Alembic version record. Back them up and verify that their schema matches the initial revision, then stamp that baseline with `alembic stamp 0001_initial_schema` and run `alembic upgrade head`. Stamping records a baseline and does not alter tables; the upgrade then adds trainer assignments. If the database already has a `trainer_id` column, inspect its schema before choosing a stamp point.

## Tests

```powershell
cd backend
python -m pytest -q
```

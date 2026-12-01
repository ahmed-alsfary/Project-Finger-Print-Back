# Backend — Smart Attendance API

Python FastAPI Clean Architecture backend (Phase 2: auth + employees + org basics).

## Stack

- FastAPI + Uvicorn
- SQLAlchemy 2 + Alembic
- PostgreSQL (production) / SQLite (local default)
- JWT + refresh tokens + OTP
- Pydantic Settings

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Default local DB is SQLite (`attendance.db`). For Postgres:

```bash
# from repo root
docker compose up -d db
# set DATABASE_URL in .env to postgresql+psycopg2://attendance:attendance@localhost:5432/attendance
```

## Run

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

- OpenAPI: http://localhost:8000/docs
- Health: http://localhost:8000/api/v1/health

Bootstrap admin (seeded on startup):

- Email: `admin@attendance.local`
- Phone: `+9647000000001`
- Password: `ChangeMeAdmin123!` (change via env)

## Migrations

```bash
alembic upgrade head
alembic revision --autogenerate -m "describe_change"
```

On first boot, `create_all` + seed also run for local convenience. Prefer Alembic in shared environments.

## Tests

```bash
pytest -q
```

## Phase 2 API surface

| Area | Endpoints |
|------|-----------|
| Auth | `POST /api/v1/auth/login` (phone+password), `/admin/login`, `/refresh-token`, `/logout` |
| Employees | CRUD + activate/suspend + list filters |
| Org | branches, departments, job-titles (create/list) |
| Health | `/api/v1/health`, `/api/v1/health/ready` |

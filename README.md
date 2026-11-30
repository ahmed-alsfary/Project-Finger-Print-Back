# Smart Attendance & Workforce Management System

Monorepo: **Python FastAPI** backend · Vue 3 admin · Flutter mobile.

## Quick start

```bash
# API
cd backend && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
# Docs: http://localhost:8000/docs
# Admin: admin@attendance.local / ChangeMeAdmin123!

# Admin UI
cd admin && npm install && npm run dev

# Mobile
cd mobile && flutter pub get && flutter run
```

Postgres (optional): `docker compose up -d db` then set `DATABASE_URL` in `backend/.env`.

## Phases

| Phase | Status |
|-------|--------|
| 1 Design docs | Done (`docs/`) |
| 2 Auth + employees | Done |
| 3 Devices | Done (lean) |
| 4 Shifts | Done (lean) |
| 5 Attendance + rules | Done (lean) |
| 6 Corrections + audit | Done (lean) |
| 7 Admin Vue | Skeleton done |
| 8 Flutter | Skeleton done |
| 9 Notifications + reports | Done (lean / in-app + FCM token store) |
| 10 Hardening | Smoke tests + compose + README |

## Layout

```text
backend/   FastAPI Clean Architecture
admin/     Vue 3 + Tailwind admin
mobile/    Flutter employee app
docs/      Architecture & contracts
```

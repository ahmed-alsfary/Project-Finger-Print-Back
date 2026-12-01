# Smart Attendance & Workforce Management System

Monorepo: **Python FastAPI** backend · Vue 3 admin · Flutter mobile.

## Production (live)

| Service | URL |
|---------|-----|
| Admin | https://finger-rumadi.cmfsa-iq.com |
| API health | https://finger-rumadi.cmfsa-iq.com/api/v1/health |
| Swagger | https://finger-rumadi.cmfsa-iq.com/docs |

- DNS pinned: `185.133.225.2`
- Backend vhost: `vhost-git-app-finger-rumadi-api` → `127.0.0.1:9120`
- Bootstrap login: `admin@finger-rumadi.cmfsa-iq.com` / `ChangeMeAdmin123!`

**Auth (no OTP):** employee login = phone + password via `POST /api/v1/auth/login`.  
Admin must set a password when creating an employee; old employees need a password set before they can sign in.

Mobile APK default API: `https://finger-rumadi.cmfsa-iq.com/api/v1`

```bash
cd mobile && ./build_apk.sh
# output: build/app/outputs/flutter-apk/app-release.apk
```

## Local quick start

```bash
# API
cd backend && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Admin UI
cd admin && npm install && npm run dev

# Mobile
cd mobile && flutter pub get && flutter run
```

## Layout

```text
backend/   FastAPI Clean Architecture
admin/     Vue 3 + Tailwind admin
mobile/    Flutter employee app
docs/      Architecture & contracts
```

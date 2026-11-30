# Phased Implementation Plan

**Rule:** Do not proceed to the next phase until the current phase is stable (tests pass, incomplete items documented, API docs updated).

---

## Phase 1 — Architecture & Design (CURRENT)

**Deliverables (documentation only under `docs/`):**
- [x] Technical architecture
- [x] Database ERD & entities
- [x] Business rules
- [x] API contracts
- [x] Implementation plan

**Exit criteria:** Stakeholder/developer review and approval of docs before any application code.

---

## Phase 2 — Backend Infrastructure, Auth, Employees (IMPLEMENTED)

**Goals:**
- [x] Scaffold monorepo folders and Python FastAPI Clean Architecture solution
- [x] PostgreSQL + SQLAlchemy 2 + Alembic migrations for identity, RBAC, org, employees
- [x] JWT + refresh tokens + OTP login (SMS provider abstracted / logging adapter)
- [x] Admin password login
- [x] Employee CRUD, activate/suspend, search/filter
- [x] Centralized error handling, logging, Pydantic validation, OpenAPI
- [x] Seed roles/permissions/settings
- [x] Docker Compose: api + postgres

**Tests:**
- [x] Unit: password/OTP hashing helpers
- [x] Integration: auth login/refresh, employee CRUD

**Exit criteria:** Authenticated API can manage employees; OpenAPI/Swagger published for implemented endpoints.

---

## Phase 3 — Device Registration & Security (LEAN DONE)

Implemented in `ops` module: register/approve/reject/revoke/reset, one active device, unauthorized blocks attendance, security events, attestation_result=`Skipped` path.

---

## Phase 4 — Shifts & Scheduling (LEAN DONE)

Shifts CRUD, assign employee/dept/branch, overnight end handling, `my-schedule`, assignment priority.

---

## Phase 5 — Attendance Processing & Rules Engine (LEAN DONE)

Check-in/out (server UTC), idempotency, late/early/OT/worked, geofence optional, append-only events, my-dashboard.

---

## Phase 6 — Corrections & Audit Logging (LEAN DONE)

Correction requests approve/reject, admin adjust, audit-logs API. Leave entity present (minimal).

---

## Phase 7 — Admin Dashboard (Vue 3) (SKELETON DONE)

Login, shell, dashboard KPIs, employees, attendance, devices, shifts, ar/en RTL.

---

## Phase 8 — Mobile Application (Flutter) (SKELETON DONE)

OTP login, device register, dashboard, large check-in/out, AR locale.

---

## Phase 9 — Notifications, Reporting, Analytics (LEAN DONE)

In-app notifications + FCM token store; report endpoints JSON; dashboard overview. (Real FCM push / Excel export = follow-up.)

---

## Phase 10 — Hardening, Tests, Deployment, Docs (LEAN DONE)

Integration smoke (auth/employees/ops), Docker Compose, README runbooks. Production hardening / CI = follow-up.

---

## Definition of Done (per phase)

1. Implementation reviewed against business rules  
2. Automated tests added/green for the phase scope  
3. Incomplete items listed in phase notes  
4. Architectural decisions updated if changed  
5. Swagger/OpenAPI updated for new endpoints  
6. No secrets committed  

---

## Suggested Immediate Next Step After Approval

Begin **Phase 2**: scaffold Python FastAPI `backend/`, `docker-compose.yml`, and Identity + Employees migrations — still no admin/mobile apps until their phases.

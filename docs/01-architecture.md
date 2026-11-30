# Technical Architecture

**Project:** Smart Attendance & Workforce Management System  
**Phase:** 1 — Architecture & Technical Design  
**Tenancy:** Single organization (multi-branch / multi-department)  
**Repository:** Monorepo (`backend/`, `admin/`, `mobile/`)

---

## 1. Overview

The system is a mobile-based employee attendance platform with:

| Component | Technology | Role |
|-----------|------------|------|
| Backend API | Python 3 + FastAPI | Auth, business logic, attendance, device verification |
| Admin Dashboard | Vue 3 + TypeScript + Vite + Tailwind CSS | Web management console |
| Mobile App | Flutter (Android + iOS) | Check-in/out, schedule, corrections |
| Database | PostgreSQL + SQLAlchemy 2 + Alembic | Persistent storage |
| Auth | JWT + Refresh Tokens + OTP | Identity |
| Device Security | Device keys + Play Integrity / App Attest | Anti account-sharing |
| Push | Firebase Cloud Messaging | Notifications |
| Deployment | Docker + Docker Compose | Local/prod packaging |

---

## 2. Monorepo Structure

```text
Project-Finger-Print-Back/
├── backend/
│   ├── app/
│   │   ├── api/                 # FastAPI routers, deps, middleware
│   │   ├── application/         # Use cases, schemas (DTOs), ports
│   │   ├── domain/              # Entities, enums, domain rules
│   │   ├── infrastructure/      # SQLAlchemy, JWT, OTP, FCM, storage
│   │   ├── shared/              # Errors, constants, result helpers
│   │   ├── main.py              # App factory / ASGI entry
│   │   └── config.py            # Settings
│   ├── alembic/                 # DB migrations
│   ├── tests/
│   │   ├── unit/
│   │   └── integration/
│   ├── requirements.txt
│   └── Dockerfile
├── admin/                       # Vue 3 admin dashboard
├── mobile/                      # Flutter mobile app
├── docker-compose.yml
├── docs/
└── README.md
```

---

## 3. Clean Architecture Layers

```mermaid
flowchart TB
  subgraph presentation [Presentation]
    Api[app.api FastAPI routers]
  end
  subgraph application [Application]
    App[app.application]
  end
  subgraph domain [Domain]
    Dom[app.domain]
  end
  subgraph infrastructure [Infrastructure]
    Infra[app.infrastructure]
  end
  subgraph shared [Shared]
    Sh[app.shared]
  end

  Api --> App
  Api --> Sh
  App --> Dom
  App --> Sh
  Infra --> App
  Infra --> Dom
  Infra --> Sh
  Dom --> Sh
```

| Layer | Allowed dependencies | Contents |
|-------|---------------------|----------|
| Domain | Shared only | Entities, enums, domain services, attendance rules abstractions |
| Application | Domain, Shared | Use cases, Pydantic schemas, ports/interfaces |
| Infrastructure | Application, Domain, Shared | SQLAlchemy, JWT, OTP SMS, FCM, object storage, attestation |
| Api | Application, Shared, Infrastructure (composition root) | Routers, deps, middleware, OpenAPI |

**Rules:**
- Domain never references Infrastructure or Api.
- Routers never use SQLAlchemy sessions for business logic directly beyond DI wiring.
- External systems are accessed only through Application interfaces implemented in Infrastructure.
- Pydantic schemas are used at API boundaries; ORM models are not exposed as response models.

---

## 4. Runtime Architecture

```mermaid
flowchart TB
  subgraph clients [Clients]
    Mobile[Flutter Mobile App]
    Admin[Vue3 Admin Dashboard]
  end
  subgraph edge [Edge]
    HTTPS[HTTPS Reverse Proxy]
  end
  subgraph api [Backend API FastAPI]
    Controllers[API Controllers]
    AuthZ[JWT and RBAC Middleware]
    AppLayer[Application Layer]
    DomainLayer[Domain and Rules Engine]
    InfraLayer[Infrastructure]
  end
  subgraph data [Data and External Services]
    PG[(PostgreSQL)]
    FCM[Firebase FCM]
    SMS[OTP SMS Provider]
    Storage[Object Storage for Selfies]
    Attest[Play Integrity / App Attest]
  end

  Mobile --> HTTPS
  Admin --> HTTPS
  HTTPS --> Controllers
  Controllers --> AuthZ --> AppLayer --> DomainLayer
  AppLayer --> InfraLayer
  InfraLayer --> PG
  InfraLayer --> FCM
  InfraLayer --> SMS
  InfraLayer --> Storage
  InfraLayer --> Attest
```

---

## 5. Backend Modules

| Module | Responsibility |
|--------|----------------|
| Identity | OTP login, JWT/refresh rotation, lockout, token revocation |
| Devices | Registration, binding, revocation, replacement, security events |
| Organization | Branches, departments, job titles, system settings, timezone |
| Employees | CRUD, Excel import, status lifecycle, profile, assignments |
| Shifts | Shift definitions, schedules, assignments, overnight handling |
| Attendance | Check-in/out, event history, idempotency, admin adjustments |
| RulesEngine | Late/early/OT/absence calculations from configurable policies |
| Geofencing | Locations, radius validation, mock-location flags |
| Notifications | FCM fan-out for employee and admin events |
| Reports | Aggregations + Excel/PDF/CSV export |
| RBAC | Roles, permissions, branch/department-scoped access |
| Audit | Immutable audit log for administrative and security actions |

Modules are logical folders/namespaces inside Application/Domain/Infrastructure — not separate deployable services in Phase 1–10. A modular monolith keeps operational simplicity while preserving clean boundaries for future extraction.

---

## 6. Authentication & Session Flow

```mermaid
sequenceDiagram
  participant App as MobileApp
  participant Api as BackendAPI
  participant SMS as SmsProvider
  participant DB as PostgreSQL

  App->>Api: POST /auth/login phoneNumber
  Api->>DB: Locate active employee/user
  Api->>SMS: Send OTP
  Api-->>App: otpChallengeId

  App->>Api: POST /auth/verify-otp challengeId + otp + deviceMeta
  Api->>DB: Validate OTP, check device binding
  alt No device registered
    Api-->>App: Requires device registration
  else Device authorized
    Api->>DB: Issue refresh token hash
    Api-->>App: accessToken + refreshToken + profile
  else Device unauthorized
    Api->>DB: Log DeviceSecurityEvent
    Api-->>App: 403 DEVICE_NOT_AUTHORIZED
  end
```

**Token policy:**
- Access token: short-lived JWT (e.g. 15 minutes), claims include `sub` (userId), `employeeId`, roles, permissions.
- Refresh token: opaque, stored hashed, rotated on each use; reuse detection revokes the family.
- Logout and device revoke invalidate refresh tokens for that device/session.

---

## 7. Device Binding Architecture

```mermaid
flowchart LR
  subgraph mobile [Mobile]
    Keystore[Hardware Keystore / Secure Enclave]
    KeyPair[Device Key Pair]
    AttestToken[Attestation Token]
  end
  subgraph server [Server]
    Reg[Device Registration]
    Verify[Signature and Attestation Verify]
    Bind[Employee Device Binding]
  end

  Keystore --> KeyPair
  KeyPair --> Reg
  AttestToken --> Verify
  Reg --> Verify --> Bind
```

**Approach:**
1. App generates a device-bound key pair in platform secure storage when available.
2. Public key + device metadata + attestation token (Play Integrity / App Attest when supported) are sent to the server.
3. Server stores public key, attestation result, and binds one **Active** device per employee by default.
4. Subsequent sensitive operations (check-in/out, device re-auth) may include a challenge signature over server nonce + payload.
5. Admin-approved replacement: revoke old device → register new → audit log + admin notification.
6. Do **not** treat IMEI, MAC, or Android ID as proof of identity.

---

## 8. Attendance Processing Pipeline

```mermaid
flowchart TD
  Request[CheckIn or CheckOut Request] --> AuthN[Authenticate JWT]
  AuthN --> Device[Verify authorized device and proof]
  Device --> Active[Verify employee Active]
  Active --> Schedule[Resolve applicable shift/schedule]
  Schedule --> Idem[Idempotency key check]
  Idem --> Geo[Optional geofence validation]
  Geo --> Selfie[Optional selfie upload]
  Selfie --> Persist[Persist AttendanceEvent with server UTC]
  Persist --> Rules[Rules engine recalculate record]
  Rules --> Notify[Enqueue notifications if needed]
  Notify --> Response[Return attendance result]
```

**Hard rules:**
- Never trust device clock for attendance time.
- Store all timestamps in UTC; convert using organization timezone for day boundaries and display.
- Attendance events are append-only; admin corrections create new events + audit entries.
- Check-in/out operations are idempotent via client-supplied `Idempotency-Key`.

---

## 9. Admin Dashboard Architecture

- Vue 3 Composition API + TypeScript + Pinia + Vue Router
- Tailwind CSS with design tokens for light/dark themes
- i18n: Arabic + English with RTL via `dir` switching
- Axios/fetch API client with JWT interceptor and refresh
- Layout: sidebar navigation, data tables, charts (dashboard KPIs)
- Permission-aware UI (hide/disable actions); backend remains source of truth

---

## 10. Mobile Application Architecture

- Flutter feature-first folders: `auth`, `dashboard`, `attendance`, `schedule`, `corrections`, `notifications`, `settings`
- Secure storage for tokens and device private key material
- Riverpod or Bloc for state (finalize at Phase 8 start; prefer Riverpod unless team standard differs)
- Cached schedule/history for offline **display**
- Offline attendance (if enabled later): queue locally, reconcile with server validation; server remains authority
- Large Check In / Check Out primary actions; clear attendance state machine UI

---

## 11. Cross-Cutting Concerns

| Concern | Approach |
|---------|----------|
| Validation | Pydantic schemas + application-level checks |
| Errors | ProblemDetails-style JSON + typed error codes |
| Logging | Structured logging (stdlib/`structlog`) → console |
| Correlation | `X-Correlation-Id` middleware |
| Rate limiting | Slowapi / custom limiter on auth and attendance endpoints |
| Secrets | Environment variables / Docker secrets; never commit |
| File upload | Content-type/size validation; store outside web root |
| Localization | API returns stable codes; clients localize messages |
| Timezone | `SystemSettings.TimeZoneId` (IANA); calculations in Domain |

---

## 12. Deployment Topology (Phase 10 target)

```yaml
# Conceptual docker-compose services
services:
  api:        # FastAPI (uvicorn)
  db:         # PostgreSQL
  minio:      # Optional object storage for selfies
  redis:      # Optional cache / rate-limit / token denylist
```

Production: HTTPS termination at reverse proxy, automated PostgreSQL backups, health checks (`/health`), application metrics.

---

## 13. Non-Functional Targets

| Requirement | Target |
|-------------|--------|
| API latency | Generally &lt; 500ms excluding external SMS/FCM/attestation |
| Scale | Designed for thousands of employees |
| Availability | Target 99.9% subject to infrastructure |
| Localization | Arabic + English, RTL |
| Compatibility | Android and iOS |
| Audit | Complete trail for attendance and admin changes |

---

## 14. Architectural Decision Records (ADR summary)

| ADR | Decision |
|-----|----------|
| ADR-001 | Modular monolith with Clean Architecture (not microservices); Python FastAPI backend |
| ADR-002 | Single-organization tenancy; branches/departments model org structure |
| ADR-003 | Monorepo for backend, admin, and mobile |
| ADR-004 | Server UTC timestamps; org timezone for business day logic |
| ADR-005 | Cryptographic device binding + optional attestation (not hardware IDs alone) |
| ADR-006 | Append-only attendance events; no silent overwrites |
| ADR-007 | Configurable rules engine; no hardcoded grace/OT values |
| ADR-008 | Selfie/face biometrics optional and consent-based |
| ADR-009 | Offline display allowed; server validates all attendance writes |

---

## 15. Out of Scope for Phase 1

- Application source code
- Migrations execution
- UI implementation
- Third-party account provisioning

Phase 1 ends when architecture, ERD, business rules, API contracts, and implementation plan are documented and approved.

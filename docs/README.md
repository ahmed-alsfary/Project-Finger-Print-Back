# Phase 1 Design Documentation

Smart Attendance & Workforce Management System — technical design (no application code in this phase).

## Locked Decisions

| Decision | Choice |
|----------|--------|
| Tenancy | Single organization (multi-branch / multi-department) |
| Repository | Monorepo: `backend/`, `admin/`, `mobile/` |
| Backend | **Python 3 + FastAPI** (not .NET), Clean Architecture, PostgreSQL, SQLAlchemy 2, Alembic |
| Admin | Vue 3 + TypeScript + Tailwind |
| Mobile | Flutter |
| Auth | JWT + refresh tokens + OTP |
| Device security | Cryptographic device binding + optional platform attestation |

## Documents

| # | Document | Description |
|---|----------|-------------|
| 1 | [01-architecture.md](01-architecture.md) | Solution structure, layers, runtime architecture, ADRs |
| 2 | [02-database-erd.md](02-database-erd.md) | ERD, entity definitions, indexes, seed strategy |
| 3 | [03-business-rules.md](03-business-rules.md) | Auth, device, shift, attendance, geofence, audit rules |
| 4 | [04-api-contracts.md](04-api-contracts.md) | REST API contracts for v1 |
| 5 | [05-implementation-plan.md](05-implementation-plan.md) | Phases 1–10 with exit criteria |
| 6 | [06-permission-catalog.md](06-permission-catalog.md) | RBAC permission codes and default role mappings |

## Review Checklist

- [ ] Architecture aligns with security and scale goals  
- [ ] ERD covers all modules without silent overwrite of attendance  
- [ ] Business rules match product expectations (grace, overnight, device replacement)  
- [ ] API surface sufficient for admin + mobile  
- [ ] Implementation plan accepted  

**After approval:** proceed to Phase 2 (backend scaffold only). Do not generate full-stack code in one step.

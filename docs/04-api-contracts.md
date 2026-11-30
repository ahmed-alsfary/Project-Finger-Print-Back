# API Contracts

**Base URL:** `/api/v1`  
**Format:** JSON  
**Auth:** `Authorization: Bearer <accessToken>` unless noted  
**Errors:** RFC 7807 ProblemDetails with stable `code` field  
**Idempotency:** Header `Idempotency-Key` on attendance write operations  
**Device proof (mobile):** Headers `X-Device-Id`, optional `X-Device-Signature`, `X-Device-Timestamp` / challenge nonce as designed in Phase 3

---

## 1. Common Conventions

### Pagination

```json
{
  "items": [],
  "page": 1,
  "pageSize": 20,
  "totalCount": 100,
  "totalPages": 5
}
```

Query: `page`, `pageSize`, `search`, `sortBy`, `sortDir`

### ProblemDetails example

```json
{
  "type": "https://api.attendance.local/errors/device-not-authorized",
  "title": "Device not authorized",
  "status": 403,
  "code": "DEVICE_NOT_AUTHORIZED",
  "traceId": "00-..."
}
```

### Selected error codes

| Code | HTTP |
|------|------|
| VALIDATION_ERROR | 400 |
| UNAUTHORIZED | 401 |
| FORBIDDEN | 403 |
| DEVICE_NOT_AUTHORIZED | 403 |
| EMPLOYEE_INACTIVE | 403 |
| NOT_FOUND | 404 |
| CONFLICT | 409 |
| DUPLICATE_CHECK_IN | 409 |
| DUPLICATE_CHECK_OUT | 409 |
| OUTSIDE_GEOFENCE | 422 |
| SHIFT_NOT_FOUND | 422 |
| RATE_LIMITED | 429 |

---

## 2. Authentication

### POST `/auth/login`
Request OTP for phone number.

**Auth:** None  
**Body:**
```json
{ "phoneNumber": "+9647XXXXXXXXX" }
```
**Response 200:**
```json
{
  "challengeId": "uuid",
  "expiresInSeconds": 300,
  "maskedDestination": "+9647****1234"
}
```

### POST `/auth/verify-otp`
**Auth:** None  
**Body:**
```json
{
  "challengeId": "uuid",
  "otp": "123456",
  "device": {
    "deviceId": "uuid-or-app-id",
    "manufacturer": "Samsung",
    "model": "SM-A...",
    "osName": "Android",
    "osVersion": "14",
    "appVersion": "1.0.0",
    "publicKey": "base64...",
    "attestationToken": "..."
  }
}
```
**Response 200 (authorized device):**
```json
{
  "accessToken": "...",
  "refreshToken": "...",
  "expiresInSeconds": 900,
  "requiresDeviceRegistration": false,
  "user": { "id": "uuid", "fullName": "...", "roles": ["Employee"] },
  "employee": { "id": "uuid", "employeeCode": "E001", "branchId": "uuid" }
}
```
**Response 200 (needs registration/approval):**
```json
{
  "requiresDeviceRegistration": true,
  "registrationStatus": "PendingApproval",
  "accessToken": null
}
```

### POST `/auth/refresh-token`
**Body:** `{ "refreshToken": "..." }`  
**Response:** new access + refresh tokens

### POST `/auth/logout`
**Auth:** Bearer  
**Body:** `{ "refreshToken": "..." }`

### POST `/auth/register-device`
Submit/complete device registration (employee authenticated or post-OTP registration token).

### POST `/auth/revoke-device`
**Permission:** `devices.revoke`  
**Body:** `{ "employeeId": "uuid", "deviceId": "uuid", "reason": "..." }`

### Admin password login (dashboard)

### POST `/auth/admin/login`
**Body:** `{ "emailOrPhone": "...", "password": "..." }`  
Returns JWT for admin users with password auth.

---

## 3. Employees

| Method | Path | Permission |
|--------|------|------------|
| GET | `/employees` | `employees.read` |
| GET | `/employees/{id}` | `employees.read` |
| POST | `/employees` | `employees.create` |
| PUT | `/employees/{id}` | `employees.update` |
| DELETE | `/employees/{id}` | `employees.delete` (soft terminate preferred) |
| POST | `/employees/{id}/activate` | `employees.update` |
| POST | `/employees/{id}/suspend` | `employees.update` |
| POST | `/employees/{id}/reset-device` | `devices.revoke` |
| GET | `/employees/{id}/attendance` | `attendance.read` |
| GET | `/employees/{id}/devices` | `devices.read` |
| POST | `/employees/import` | `employees.import` | multipart Excel |

**Employee DTO (write):**
```json
{
  "fullName": "string",
  "phoneNumber": "string",
  "employeeCode": "string",
  "departmentId": "uuid",
  "branchId": "uuid",
  "jobTitleId": "uuid",
  "hireDate": "2026-01-15",
  "notes": "string"
}
```

---

## 4. Organization

### Branches
`GET/POST /branches`  
`GET/PUT/DELETE /branches/{id}`

### Departments
`GET/POST /departments`  
`GET/PUT/DELETE /departments/{id}`

### Job titles
`GET/POST /job-titles`  
`PUT/DELETE /job-titles/{id}`

### System settings
`GET /settings`  
`PUT /settings` — permission `settings.update`

---

## 5. Devices

| Method | Path | Permission |
|--------|------|------------|
| GET | `/devices` | `devices.read` |
| GET | `/devices/{id}` | `devices.read` |
| GET | `/devices/pending` | `devices.approve` |
| POST | `/devices/{id}/approve` | `devices.approve` |
| POST | `/devices/{id}/reject` | `devices.approve` |
| POST | `/devices/{id}/revoke` | `devices.revoke` |
| GET | `/devices/security-events` | `devices.read` / Auditor |

---

## 6. Shifts

| Method | Path | Permission |
|--------|------|------------|
| GET | `/shifts` | `shifts.read` |
| POST | `/shifts` | `shifts.create` |
| GET | `/shifts/{id}` | `shifts.read` |
| PUT | `/shifts/{id}` | `shifts.update` |
| POST | `/shifts/assign` | `shifts.assign` |
| GET | `/shifts/my-schedule` | Employee (own) |
| GET | `/schedules` | `shifts.read` |
| POST | `/schedules` | `shifts.assign` |
| PUT | `/schedules/{id}` | `shifts.assign` |

**Assign body:**
```json
{
  "shiftId": "uuid",
  "employeeIds": ["uuid"],
  "departmentId": null,
  "branchId": null,
  "effectiveFrom": "2026-01-01",
  "effectiveTo": null
}
```

**Shift body:** includes start/end times, grace, windows, overnight flag, applicableDays, overtimePolicy.

---

## 7. Attendance

### POST `/attendance/check-in`
**Headers:** Bearer, `Idempotency-Key`, `X-Device-Id`, device proof headers  
**Body:**
```json
{
  "latitude": 33.3152,
  "longitude": 44.3661,
  "gpsAccuracyMeters": 12.5,
  "selfieBase64": null,
  "clientRequestId": "uuid",
  "mockLocationSuspected": false
}
```
**Response 200:**
```json
{
  "attendanceRecordId": "uuid",
  "eventId": "uuid",
  "serverTimestampUtc": "2026-11-30T05:17:00Z",
  "status": "Late",
  "lateMinutes": 7,
  "shiftId": "uuid",
  "workDate": "2026-11-30",
  "locationValidationStatus": "InsideGeofence"
}
```

### POST `/attendance/check-out`
Same headers/body pattern; returns worked/early/OT metrics.

### GET `/attendance/my-history`
Employee own history: `from`, `to`, pagination.

### GET `/attendance/my-dashboard`
Mobile dashboard aggregate: name, code, today shift, times, status, worked hours, actions allowed.

### GET `/attendance`
Admin list with filters: employeeId, departmentId, branchId, shiftId, dateFrom, dateTo, status.

### GET `/attendance/{id}`
Detail including events, GPS, selfie refs.

### PUT `/attendance/{id}`
**Permission:** `attendance.adjust`  
Admin correction of effective times with required `reason`.

### POST `/attendance`
**Permission:** `attendance.adjust`  
Manual create missing record.

---

## 8. Correction Requests

| Method | Path | Notes |
|--------|------|-------|
| POST | `/attendance-requests` | Employee create |
| GET | `/attendance-requests` | Own or admin filtered |
| GET | `/attendance-requests/{id}` | |
| POST | `/attendance-requests/{id}/approve` | `attendance.approve` |
| POST | `/attendance-requests/{id}/reject` | `attendance.approve` |
| POST | `/attendance-requests/{id}/cancel` | Owner, if Pending |

**Create body:**
```json
{
  "attendanceDate": "2026-11-29",
  "attendanceRecordId": null,
  "requestedCheckInAtUtc": "2026-11-29T05:05:00Z",
  "requestedCheckOutAtUtc": "2026-11-29T13:02:00Z",
  "reasonCode": "ForgotCheckIn",
  "reasonText": "...",
  "attachmentUrls": []
}
```

---

## 9. Geofences

| Method | Path | Permission |
|--------|------|------------|
| GET | `/geofences` | `geofences.read` |
| POST | `/geofences` | `geofences.manage` |
| PUT | `/geofences/{id}` | `geofences.manage` |
| DELETE | `/geofences/{id}` | `geofences.manage` |

```json
{
  "branchId": "uuid",
  "name": "Baghdad Branch",
  "latitude": 33.3152,
  "longitude": 44.3661,
  "radiusMeters": 150,
  "isEnabled": true
}
```

---

## 10. Leave

| Method | Path |
|--------|------|
| GET/POST | `/leave-requests` |
| POST | `/leave-requests/{id}/approve` |
| POST | `/leave-requests/{id}/reject` |
| POST | `/leave-requests/{id}/cancel` |

---

## 11. Notifications

| Method | Path |
|--------|------|
| GET | `/notifications` | Current user |
| POST | `/notifications/{id}/read` | |
| POST | `/notifications/read-all` | |
| POST | `/notifications/device-token` | Register FCM token |

---

## 12. Reports

All require appropriate `reports.*` permission. Query: `from`, `to`, `branchId`, `departmentId`, `employeeId`, `format=json|xlsx|pdf|csv`

| Path |
|------|
| GET `/reports/daily-attendance` |
| GET `/reports/monthly-attendance` |
| GET `/reports/late-arrivals` |
| GET `/reports/early-departures` |
| GET `/reports/absences` |
| GET `/reports/working-hours` |
| GET `/reports/overtime` |
| GET `/reports/shifts` |
| GET `/reports/employees/{id}` |
| GET `/reports/departments` |
| GET `/reports/branches` |
| GET `/reports/devices` |
| GET `/reports/security` |
| GET `/reports/attendance-corrections` |

---

## 13. RBAC Admin

| Method | Path | Permission |
|--------|------|------------|
| GET | `/roles` | `roles.read` |
| GET | `/permissions` | `roles.read` |
| PUT | `/roles/{id}/permissions` | `roles.manage` |
| PUT | `/users/{id}/roles` | `roles.manage` |

---

## 14. Audit

| Method | Path | Permission |
|--------|------|------------|
| GET | `/audit-logs` | `audit.read` |
| GET | `/audit-logs/{id}` | `audit.read` |

Filters: actorUserId, entityType, entityId, from, to, action.

---

## 15. Dashboard KPIs (Admin)

### GET `/dashboard/overview`
**Permission:** `dashboard.read`

```json
{
  "totalEmployees": 1200,
  "currentlyWorking": 430,
  "absentToday": 20,
  "lateToday": 35,
  "onLeaveToday": 12,
  "notCheckedOut": 18,
  "recentDevices": [],
  "unauthorizedDeviceAttempts24h": 4,
  "charts": {
    "daily": [],
    "weekly": [],
    "monthly": []
  }
}
```

---

## 16. Health

| Method | Path | Auth |
|--------|------|------|
| GET | `/health` | None |
| GET | `/health/ready` | None |

---

## 17. OpenAPI

- Swagger UI enabled in Development
- All endpoints documented with schemas, auth requirements, and error codes
- Versioning via URL prefix `/api/v1`; breaking changes require `/api/v2`

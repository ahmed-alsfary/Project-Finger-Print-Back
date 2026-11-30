# Database ERD & Entity Definitions

**Database:** PostgreSQL  
**ORM:** SQLAlchemy 2.0 (async)  
**Migrations:** Alembic  
**Timestamps:** Stored in UTC (`timestamptz`)  
**Business day:** Derived using `SystemSettings.TimeZoneId`

---

## 1. ERD Overview

```mermaid
erDiagram
  Users ||--o| Employees : has
  Users ||--o{ UserRoles : has
  Roles ||--o{ UserRoles : grants
  Roles ||--o{ RolePermissions : grants
  Permissions ||--o{ RolePermissions : included

  Employees }o--|| Departments : belongs
  Employees }o--|| Branches : worksAt
  Employees }o--o| JobTitles : holds
  Employees ||--o{ Devices : owns
  Employees ||--o{ DeviceRegistrations : history
  Employees ||--o{ ShiftAssignments : assigned
  Employees ||--o{ AttendanceRecords : attends
  Employees ||--o{ AttendanceCorrectionRequests : requests
  Employees ||--o{ LeaveRequests : requests
  Employees ||--o{ Notifications : receives

  Branches ||--o{ Departments : contains
  Branches ||--o{ Geofences : has
  Branches ||--o{ Employees : employs

  Shifts ||--o{ ShiftSchedules : scheduled
  Shifts ||--o{ ShiftAssignments : assigned
  Shifts ||--o{ AttendanceRecords : applies

  AttendanceRecords ||--o{ AttendanceEvents : history
  AttendanceRecords ||--o{ AttendanceCorrectionRequests : correctedBy
  Devices ||--o{ DeviceSecurityEvents : logs
  Devices ||--o{ DeviceRegistrations : versions

  Users ||--o{ AuditLogs : actor
  Users ||--o{ RefreshTokens : sessions
```

---

## 2. Naming & Conventions

| Convention | Rule |
|------------|------|
| Primary keys | `uuid` (`Id`) |
| Soft delete | Only where business requires history retention without hard delete; prefer status flags for Employees/Devices |
| Audit columns | `CreatedAtUtc`, `CreatedBy`, `UpdatedAtUtc`, `UpdatedBy` on mutable entities |
| Immutable tables | `AuditLogs`, `AttendanceEvents`, `DeviceSecurityEvents` — no update/delete via app |
| Money/duration | Integers for minutes; `numeric` only if needed later |
| Strings | `citext` optional for email/phone uniqueness; otherwise `varchar` with lengths |
| Indexes | Foreign keys + frequent filter columns (branch, department, date, status) |

---

## 3. Entity Definitions

### 3.1 Identity & RBAC

#### Users
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| PhoneNumber | varchar(32) UK | Primary login identifier for employees |
| Email | varchar(256) NULL | Optional for admin users |
| PasswordHash | varchar(512) NULL | Admins may use password; employees use OTP |
| FullName | varchar(200) | |
| IsActive | bool | |
| FailedLoginCount | int | |
| LockoutEndUtc | timestamptz NULL | |
| LastLoginAtUtc | timestamptz NULL | |
| PreferredLanguage | varchar(10) | `ar` / `en` |
| CreatedAtUtc | timestamptz | |
| UpdatedAtUtc | timestamptz | |

#### Roles
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| Name | varchar(100) UK | SuperAdmin, HrManager, BranchManager, Supervisor, Employee, Auditor |
| Description | varchar(500) | |
| IsSystem | bool | Seeded roles cannot be deleted |
| CreatedAtUtc | timestamptz | |

#### Permissions
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| Code | varchar(150) UK | e.g. `employees.read`, `attendance.adjust` |
| Module | varchar(100) | |
| Description | varchar(500) | |

#### UserRoles
| Column | Type | Notes |
|--------|------|-------|
| UserId | uuid PK/FK | |
| RoleId | uuid PK/FK | |
| BranchId | uuid NULL FK | Scope for BranchManager |
| DepartmentId | uuid NULL FK | Optional scope |
| AssignedAtUtc | timestamptz | |

#### RolePermissions
| Column | Type | Notes |
|--------|------|-------|
| RoleId | uuid PK/FK | |
| PermissionId | uuid PK/FK | |

#### RefreshTokens
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| UserId | uuid FK | |
| DeviceId | uuid NULL FK | |
| TokenHash | varchar(128) UK | |
| FamilyId | uuid | Rotation family |
| ExpiresAtUtc | timestamptz | |
| RevokedAtUtc | timestamptz NULL | |
| ReplacedByTokenId | uuid NULL | |
| CreatedAtUtc | timestamptz | |
| CreatedByIp | varchar(64) NULL | |

#### OtpChallenges
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| PhoneNumber | varchar(32) | |
| CodeHash | varchar(128) | |
| ExpiresAtUtc | timestamptz | |
| AttemptCount | int | |
| ConsumedAtUtc | timestamptz NULL | |
| CreatedAtUtc | timestamptz | |

---

### 3.2 Organization

#### Branches
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| Code | varchar(50) UK | |
| NameAr | varchar(200) | |
| NameEn | varchar(200) | |
| Address | varchar(500) NULL | |
| TimeZoneId | varchar(100) NULL | Override org default if needed |
| IsActive | bool | |
| CreatedAtUtc | timestamptz | |
| UpdatedAtUtc | timestamptz | |

#### Departments
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| BranchId | uuid NULL FK | Optional branch link |
| Code | varchar(50) UK | |
| NameAr | varchar(200) | |
| NameEn | varchar(200) | |
| ParentDepartmentId | uuid NULL FK | Hierarchy |
| IsActive | bool | |
| CreatedAtUtc | timestamptz | |
| UpdatedAtUtc | timestamptz | |

#### JobTitles
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| Code | varchar(50) UK | |
| NameAr | varchar(200) | |
| NameEn | varchar(200) | |
| IsActive | bool | |

#### SystemSettings
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | Singleton row or key-value |
| OrganizationName | varchar(200) | |
| TimeZoneId | varchar(100) | IANA, e.g. `Asia/Baghdad` |
| DefaultLanguage | varchar(10) | |
| GeofenceEnforced | bool | |
| SelfieRequiredOnCheckIn | bool | |
| SelfieRequiredOnCheckOut | bool | |
| FaceVerificationEnabled | bool | Advanced optional |
| OfflineAttendanceEnabled | bool | Default false |
| MaxOtpAttempts | int | |
| AccessTokenMinutes | int | |
| RefreshTokenDays | int | |
| UpdatedAtUtc | timestamptz | |
| UpdatedBy | uuid NULL | |

Alternatively implement as `SystemSettingEntries (Key, Value, ValueType)` for extensibility; Application maps known keys.

---

### 3.3 Employees

#### Employees
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | Internal Employee ID |
| UserId | uuid UK FK | Link to Users |
| EmployeeCode | varchar(50) UK | Company code |
| FullName | varchar(200) | |
| PhoneNumber | varchar(32) UK | |
| DepartmentId | uuid NULL FK | |
| BranchId | uuid NULL FK | |
| JobTitleId | uuid NULL FK | |
| Status | varchar(30) | Active, Suspended, Terminated |
| HireDate | date | |
| ProfileImageUrl | varchar(1000) NULL | |
| Notes | text NULL | Admin notes |
| CurrentDeviceId | uuid NULL FK | Active authorized device |
| CreatedAtUtc | timestamptz | |
| UpdatedAtUtc | timestamptz | |
| CreatedBy | uuid NULL | |
| UpdatedBy | uuid NULL | |

**Indexes:** `(BranchId, Status)`, `(DepartmentId, Status)`, `FullName` (trigram optional), `EmployeeCode`, `PhoneNumber`.

---

### 3.4 Devices

#### Devices
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | Application-generated device id |
| EmployeeId | uuid FK | |
| PublicKey | text NULL | Device public key |
| Manufacturer | varchar(100) NULL | |
| Model | varchar(100) NULL | |
| OsName | varchar(50) NULL | Android / iOS |
| OsVersion | varchar(50) NULL | |
| AppVersion | varchar(50) NULL | |
| AttestationResult | varchar(50) NULL | Passed / Failed / Unavailable / Skipped |
| AttestationRawRef | varchar(500) NULL | Storage ref for raw payload if retained |
| Status | varchar(30) | Pending, Active, Revoked, Replaced |
| RegisteredAtUtc | timestamptz | |
| LastActiveAtUtc | timestamptz NULL | |
| RevokedAtUtc | timestamptz NULL | |
| RevokedBy | uuid NULL | |
| RevokeReason | varchar(500) NULL | |

#### DeviceRegistrations
History of registration/replacement attempts.

| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| EmployeeId | uuid FK | |
| DeviceId | uuid FK | |
| Action | varchar(50) | Register, ReplaceRequest, Approve, Reject, Revoke |
| RequestedAtUtc | timestamptz | |
| ReviewedBy | uuid NULL | |
| ReviewedAtUtc | timestamptz NULL | |
| Notes | varchar(500) NULL | |
| MetadataJson | jsonb NULL | |

#### DeviceSecurityEvents
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| EmployeeId | uuid NULL FK | |
| DeviceId | uuid NULL FK | |
| EventType | varchar(100) | UnauthorizedLogin, AttestationFailed, ReplayDetected, etc. |
| Severity | varchar(30) | |
| Message | varchar(1000) | |
| IpAddress | varchar(64) NULL | |
| MetadataJson | jsonb NULL | |
| CreatedAtUtc | timestamptz | Immutable |

---

### 3.5 Shifts & Scheduling

#### Shifts
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| Name | varchar(150) | |
| Code | varchar(50) UK | |
| ShiftType | varchar(30) | Fixed, Flexible, Rotating, Overnight, Custom |
| StartTime | time | Local clock time in org/branch TZ |
| EndTime | time | |
| BreakDurationMinutes | int | |
| GracePeriodMinutes | int | Late grace |
| EarlyCheckInWindowMinutes | int | |
| LateCheckInLimitMinutes | int NULL | Hard cutoff optional |
| EarlyDepartureAllowanceMinutes | int | |
| IsOvernight | bool | Crosses midnight |
| OvertimePolicyJson | jsonb | Configurable OT rules |
| ApplicableDays | varchar(50) | e.g. `1,2,3,4,5` (Mon–Fri) or flags |
| Status | varchar(20) | Active / Inactive |
| CreatedAtUtc | timestamptz | |
| UpdatedAtUtc | timestamptz | |

#### ShiftAssignments
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| ShiftId | uuid FK | |
| EmployeeId | uuid NULL FK | Mutually: employee OR department OR branch |
| DepartmentId | uuid NULL FK | |
| BranchId | uuid NULL FK | |
| EffectiveFrom | date | |
| EffectiveTo | date NULL | |
| Priority | int | Higher wins when overlapping |
| CreatedAtUtc | timestamptz | |
| CreatedBy | uuid NULL | |

#### ShiftSchedules
Concrete calendar instances (weekly/monthly/rotating/special dates).

| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| EmployeeId | uuid FK | |
| ShiftId | uuid FK | |
| WorkDate | date | Business date in org TZ |
| StartAtUtc | timestamptz | Resolved absolute start |
| EndAtUtc | timestamptz | Resolved absolute end (handles overnight) |
| Source | varchar(30) | Assignment, Manual, Rotation, Special |
| Notes | varchar(500) NULL | |
| CreatedAtUtc | timestamptz | |
| UpdatedAtUtc | timestamptz | |

**Unique:** `(EmployeeId, WorkDate, ShiftId)` or business-defined uniqueness for multi-shift days.

---

### 3.6 Attendance

#### AttendanceRecords
One logical attendance session per employee per work date (or per shift when multiple shifts/day).

| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| EmployeeId | uuid FK | |
| ShiftId | uuid NULL FK | |
| ShiftScheduleId | uuid NULL FK | |
| WorkDate | date | Business date |
| Status | varchar(30) | NotCheckedIn, CheckedIn, CheckedOut, Late, Absent, OnLeave, PendingApproval, Partial |
| CheckInAtUtc | timestamptz NULL | Current effective value |
| CheckOutAtUtc | timestamptz NULL | |
| LateMinutes | int | |
| EarlyDepartureMinutes | int | |
| WorkedMinutes | int | |
| BreakMinutes | int | |
| OvertimeMinutes | int | |
| LocationValidationStatus | varchar(30) NULL | |
| IsManual | bool | Created/adjusted by admin |
| Notes | varchar(1000) NULL | |
| CreatedAtUtc | timestamptz | |
| UpdatedAtUtc | timestamptz | |

**Unique:** `(EmployeeId, WorkDate, ShiftId)` where ShiftId may be sentinel UUID for open schedules if needed.

#### AttendanceEvents
Append-only history.

| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| AttendanceRecordId | uuid FK | |
| EmployeeId | uuid FK | |
| DeviceId | uuid NULL FK | |
| EventType | varchar(50) | CheckIn, CheckOut, ManualCorrection, AdminAdjustment, DeviceVerification, Rejection, Approval |
| ServerTimestampUtc | timestamptz | Trusted time |
| Latitude | double NULL | |
| Longitude | double NULL | |
| GpsAccuracyMeters | double NULL | |
| LocationValidationStatus | varchar(30) NULL | |
| SelfieUrl | varchar(1000) NULL | |
| SecurityValidationResult | varchar(50) NULL | |
| IdempotencyKey | varchar(100) NULL | Unique when present |
| ActorUserId | uuid NULL | Admin/employee |
| OriginalValueJson | jsonb NULL | For adjustments |
| NewValueJson | jsonb NULL | |
| Reason | varchar(1000) NULL | |
| MetadataJson | jsonb NULL | |
| CreatedAtUtc | timestamptz | |

**Unique index:** `IdempotencyKey` WHERE NOT NULL.

#### AttendanceCorrectionRequests
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| EmployeeId | uuid FK | |
| AttendanceRecordId | uuid NULL FK | |
| AttendanceDate | date | |
| RequestedCheckInAtUtc | timestamptz NULL | |
| RequestedCheckOutAtUtc | timestamptz NULL | |
| ReasonCode | varchar(50) | ForgotCheckIn, ForgotCheckOut, GpsFailure, DeviceIssue, IncorrectRecord |
| ReasonText | varchar(1000) | |
| AttachmentUrls | jsonb NULL | |
| Status | varchar(30) | Pending, Approved, Rejected, Cancelled |
| ReviewerUserId | uuid NULL | |
| ReviewedAtUtc | timestamptz NULL | |
| ReviewNotes | varchar(1000) NULL | |
| CreatedAtUtc | timestamptz | |
| UpdatedAtUtc | timestamptz | |

---

### 3.7 Geofencing

#### Geofences
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| BranchId | uuid FK | |
| Name | varchar(200) | |
| Latitude | double | |
| Longitude | double | |
| RadiusMeters | int | |
| IsEnabled | bool | |
| CreatedAtUtc | timestamptz | |
| UpdatedAtUtc | timestamptz | |

---

### 3.8 Leave, Notifications, Audit

#### LeaveRequests
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| EmployeeId | uuid FK | |
| StartDate | date | |
| EndDate | date | |
| LeaveType | varchar(50) | |
| Status | varchar(30) | Pending, Approved, Rejected, Cancelled |
| Reason | varchar(1000) NULL | |
| ReviewerUserId | uuid NULL | |
| ReviewedAtUtc | timestamptz NULL | |
| CreatedAtUtc | timestamptz | |

#### Notifications
| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| UserId | uuid FK | |
| TitleAr | varchar(200) | |
| TitleEn | varchar(200) | |
| BodyAr | varchar(1000) | |
| BodyEn | varchar(1000) | |
| Category | varchar(50) | |
| PayloadJson | jsonb NULL | |
| IsRead | bool | |
| SentAtUtc | timestamptz NULL | |
| CreatedAtUtc | timestamptz | |

#### AuditLogs
Immutable.

| Column | Type | Notes |
|--------|------|-------|
| Id | uuid PK | |
| ActorUserId | uuid NULL | |
| Action | varchar(100) | |
| EntityType | varchar(100) | |
| EntityId | varchar(64) | |
| OriginalValueJson | jsonb NULL | |
| NewValueJson | jsonb NULL | |
| Reason | varchar(1000) NULL | |
| IpAddress | varchar(64) NULL | |
| CorrelationId | varchar(64) NULL | |
| CreatedAtUtc | timestamptz | |

---

## 4. Important Database Rules

1. Attendance links to Employees and (when applicable) Shifts / ShiftSchedules.
2. Device registrations link to Employees; history is preserved in `DeviceRegistrations`.
3. `AttendanceEvents` are never silently overwritten or deleted by normal admin UI.
4. `AuditLogs` are immutable from administrative interfaces (DB role / app soft-block).
5. All timestamps stored in UTC (`timestamptz`).
6. Organization timezone drives work-date assignment and lateness calculations.
7. Overnight shifts: `ShiftSchedules.StartAtUtc` / `EndAtUtc` span two calendar dates; `WorkDate` is the shift’s business start date.
8. Prefer restrictive FK deletes (`Restrict` / `NoAction`) on historical tables.

---

## 5. Seed Data (Phase 2)

- Roles: SuperAdmin, HrManager, BranchManager, Supervisor, Employee, Auditor
- Full permission catalog and RolePermissions mappings
- Default SystemSettings (`TimeZoneId = Asia/Baghdad` unless overridden)
- Initial Super Admin user (credentials via secure env bootstrap)

---

## 6. Migration Strategy

- All schema changes via Alembic migrations
- No manual production schema edits
- Integration tests may use SQLite/in-memory for Phase 2; PostgreSQL for CI preferred

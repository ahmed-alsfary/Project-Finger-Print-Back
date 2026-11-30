# Business Rules Specification

All numeric thresholds (grace, early window, OT, radius) are **configurable** via Shifts and SystemSettings — never hardcoded in application logic beyond reading configuration.

---

## 1. Identity & Access

| ID | Rule |
|----|------|
| AUTH-01 | Employees authenticate primarily via phone number + OTP. |
| AUTH-02 | OTP is single-use, time-limited, hashed at rest, and rate-limited. |
| AUTH-03 | Exceeding max OTP/login failures triggers temporary lockout. |
| AUTH-04 | Access tokens are short-lived JWTs; refresh tokens rotate on use. |
| AUTH-05 | Refresh token reuse of a revoked/rotated token invalidates the token family. |
| AUTH-06 | Logout revokes the current refresh token (and optionally all device sessions). |
| AUTH-07 | All authorization is enforced server-side using RBAC permissions. |
| AUTH-08 | BranchManager access is scoped to assigned branch(es). |
| AUTH-09 | Supervisor access is scoped to assigned employees. |
| AUTH-10 | Auditor role is read-only for records and audit logs. |
| AUTH-11 | Suspended or Terminated employees cannot obtain new sessions or perform attendance. |

---

## 2. Employee Lifecycle

| ID | Rule |
|----|------|
| EMP-01 | EmployeeCode and PhoneNumber are unique within the organization. |
| EMP-02 | Status values: Active, Suspended, Terminated. |
| EMP-03 | Only Active employees can check in/out. |
| EMP-04 | Suspend preserves history; blocks login and attendance. |
| EMP-05 | Device reset by admin revokes current device and requires re-registration approval flow. |
| EMP-06 | Excel import validates required fields and reports row-level errors without partial silent failure (transactional batch or explicit partial-success report). |
| EMP-07 | Profile image is optional; stored via secure object storage. |

---

## 3. Device Binding (Anti Account-Sharing)

| ID | Rule |
|----|------|
| DEV-01 | Default: one Active authorized device per employee. |
| DEV-02 | First successful registration after OTP may auto-bind or require admin approval based on SystemSettings (default: auto-bind on first device, admin approval on replacement). |
| DEV-03 | Login/attendance from a non-Active device is blocked. |
| DEV-04 | Device identity is based on app-generated device id + cryptographic public key + optional platform attestation — not IMEI/MAC/Android ID alone. |
| DEV-05 | Admin can revoke a device; revoked devices cannot perform attendance. |
| DEV-06 | Device replacement requires admin authorization; previous device becomes Replaced/Revoked. |
| DEV-07 | New registration / unauthorized attempt notifies administrators. |
| DEV-08 | All registration, approval, rejection, and revocation actions are audited. |
| DEV-09 | App reinstall that loses key material is treated as a new device and may require admin reauthorization. |
| DEV-10 | Sensitive attendance requests may require a signed challenge using the registered device private key. |

---

## 4. Shift Resolution

| ID | Rule |
|----|------|
| SFT-01 | Supported types: Fixed, Flexible, Rotating, Overnight, Custom; multiple shifts per day allowed. |
| SFT-02 | Overnight shifts set `IsOvernight = true`; end datetime is on the next calendar day. |
| SFT-03 | WorkDate for an overnight shift is the business date of the shift **start**. |
| SFT-04 | Assignment priority: specific employee assignment &gt; department &gt; branch; higher Priority wins ties. |
| SFT-05 | Special date schedules override recurring assignments for that WorkDate. |
| SFT-06 | Inactive shifts cannot be newly assigned. |
| SFT-07 | Shift assignment changes write an audit trail. |
| SFT-08 | ApplicableDays restrict which weekdays a recurring shift applies. |

### Overnight example

| Shift | Start | End | WorkDate for attendance |
|-------|-------|-----|-------------------------|
| Night | 00:00 | 08:00 | Calendar date of that night start |
| Evening | 16:00 | 00:00 | Calendar date of 16:00 start; checkout may be next calendar day |

Events are attributed using resolved `StartAtUtc`/`EndAtUtc`, not naive local date of the device event.

---

## 5. Check-In Rules

| ID | Rule |
|----|------|
| IN-01 | Employee must be authenticated. |
| IN-02 | Device must be Active and bound to the employee. |
| IN-03 | Device cryptographic proof must validate when required. |
| IN-04 | Employee status must be Active. |
| IN-05 | An applicable schedule/shift/policy must exist for the current time window. |
| IN-06 | Duplicate check-in for the same open session is rejected (unless idempotent replay of same key). |
| IN-07 | If geofence enforcement is enabled, location must be present, accuracy within configured max, and inside an allowed geofence for the employee's branch (or assigned geofences). |
| IN-08 | Mock-location signals (when detected) flag the event as suspicious; configurable policy may Reject or AllowWithFlag. |
| IN-09 | Attendance timestamp = **server UTC**, never device clock. |
| IN-10 | Early check-in allowed only within `EarlyCheckInWindowMinutes` before shift start. |
| IN-11 | If `LateCheckInLimitMinutes` is set and exceeded, check-in is rejected or marked exception per policy. |
| IN-12 | Optional selfie: must be live capture upload; gallery selection not accepted when live capture required. |
| IN-13 | Idempotency-Key required (or strongly recommended) for mobile check-in; identical key returns original result. |

### Lateness calculation (example)

- Shift start: 08:00, Grace: 10 minutes  
- Check-in (org local): 08:17  
- Late minutes = max(0, 17 - 10) = **7**  
- Status: **Late** (and CheckedIn)

---

## 6. Check-Out Rules

| ID | Rule |
|----|------|
| OUT-01 | Validate Active employee + authorized device. |
| OUT-02 | An open attendance session (checked in, not checked out) must exist. |
| OUT-03 | Duplicate checkout rejected except idempotent replay. |
| OUT-04 | Server UTC used for checkout timestamp. |
| OUT-05 | Worked duration = checkout − check-in − configured break (per policy). |
| OUT-06 | Early departure minutes calculated vs shift end minus allowance. |
| OUT-07 | Overtime calculated per shift OvertimePolicyJson. |
| OUT-08 | GPS/selfie rules mirror check-in when enabled for checkout. |
| OUT-09 | Status updates to CheckedOut (may retain Late flag historically via events / LateMinutes). |

---

## 7. Attendance Status Model

| Status | Meaning |
|--------|---------|
| NotCheckedIn | No check-in for expected session |
| CheckedIn | Currently working |
| CheckedOut | Completed session |
| Late | Checked in after grace (may coexist with CheckedIn/CheckedOut as computed flag or status) |
| Absent | Expected to work, no valid attendance by cutoff |
| OnLeave | Approved leave covers the work date |
| PendingApproval | Correction or exception awaiting review |
| Partial | Missing check-in or check-out |

**Implementation note:** Persist primary `Status` plus numeric metrics (`LateMinutes`, etc.). Late can be represented as Status=Late while CheckedIn/CheckedOut reflected by presence of timestamps; API returns a clear `currentState` for mobile dashboard.

---

## 8. Attendance Event Integrity

| ID | Rule |
|----|------|
| EVT-01 | Never overwrite history silently. |
| EVT-02 | Check-in, check-out, corrections, admin adjustments, device verification, rejection, and approval each create AttendanceEvents. |
| EVT-03 | Admin adjustments store actor, original value, new value, reason, timestamp. |
| EVT-04 | Effective CheckInAtUtc/CheckOutAtUtc on AttendanceRecords reflect the latest approved state. |
| EVT-05 | Replay protection: nonce/signature window + idempotency keys. |

---

## 9. Correction Requests

| ID | Rule |
|----|------|
| COR-01 | Employees may submit requests for forgot in/out, GPS failure, device issue, incorrect record. |
| COR-02 | Statuses: Pending, Approved, Rejected, Cancelled. |
| COR-03 | Only Pending can be approved/rejected by authorized roles; employee may Cancel while Pending. |
| COR-04 | Approval updates AttendanceRecord effective times, writes AttendanceEvent + AuditLog. |
| COR-05 | Rejection stores review notes; no attendance mutation. |

---

## 10. Rules Engine Outputs

Configurable calculations:

- Late minutes  
- Early departure minutes  
- Total working duration  
- Break duration  
- Overtime  
- Missing check-in / check-out  
- Absence  
- Partial attendance  
- Exception flags  

Engine inputs: Shift policy + SystemSettings + AttendanceEvents + LeaveRequests + server time.

---

## 11. Geofencing

| ID | Rule |
|----|------|
| GEO-01 | Enforcement is optional via SystemSettings / branch policy. |
| GEO-02 | Allowed if distance(employee, geofence center) ≤ RadiusMeters and geofence enabled. |
| GEO-03 | Accuracy worse than configured threshold may reject or flag. |
| GEO-04 | GPS alone is not absolute proof of presence; combine with device binding and audit. |
| GEO-05 | Location history retained on AttendanceEvents. |

---

## 12. Selfie / Biometrics (Optional)

| ID | Rule |
|----|------|
| BIO-01 | Selfie capture optional per settings. |
| BIO-02 | Live camera only when required; no gallery pick. |
| BIO-03 | Face match / liveness are optional advanced features, consent-based. |
| BIO-04 | Retention and access governed by privacy policy settings. |

---

## 13. Notifications

| Audience | Triggers |
|----------|----------|
| Employee | Shift assignment/change, reminders, late notice, correction status, device registration result |
| Admin | Unauthorized login, new device request, exceptions, missing checkout, late arrival, revocation, repeated failures |

---

## 14. Reporting

Reports filter by date range, department, branch, employee and export Excel/PDF/CSV:

Daily, Monthly, Late, Early Departure, Absence, Working Hours, Overtime, Shift, Employee, Department, Branch, Device, Security, Corrections.

---

## 15. Audit

| ID | Rule |
|----|------|
| AUD-01 | Administrative modifications to employees, shifts, attendance, devices, roles write AuditLogs. |
| AUD-02 | Audit logs are immutable via normal APIs. |
| AUD-03 | Security-relevant device events also write DeviceSecurityEvents. |

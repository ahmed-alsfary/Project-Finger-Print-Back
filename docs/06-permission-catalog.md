# RBAC Permission Catalog

Permissions are enforced on the backend. Frontend uses the same codes for UX only.

---

## Permission Codes

| Code | Module | Description |
|------|--------|-------------|
| `dashboard.read` | Dashboard | View admin KPIs and charts |
| `employees.read` | Employees | List/view employees |
| `employees.create` | Employees | Create employees |
| `employees.update` | Employees | Edit / activate / suspend |
| `employees.delete` | Employees | Terminate / delete |
| `employees.import` | Employees | Excel import |
| `branches.read` | Organization | View branches |
| `branches.manage` | Organization | Create/update/delete branches |
| `departments.read` | Organization | View departments |
| `departments.manage` | Organization | Manage departments |
| `jobtitles.manage` | Organization | Manage job titles |
| `settings.update` | Organization | Update system settings |
| `devices.read` | Devices | View devices and security events |
| `devices.approve` | Devices | Approve/reject registration |
| `devices.revoke` | Devices | Revoke / reset device |
| `shifts.read` | Shifts | View shifts and schedules |
| `shifts.create` | Shifts | Create shifts |
| `shifts.update` | Shifts | Update shifts |
| `shifts.assign` | Shifts | Assign schedules |
| `attendance.read` | Attendance | View attendance (scoped) |
| `attendance.adjust` | Attendance | Manual create/correct |
| `attendance.approve` | Attendance | Approve/reject corrections |
| `attendance.monitor` | Attendance | Real-time monitoring |
| `geofences.read` | Geofencing | View geofences |
| `geofences.manage` | Geofencing | Manage geofences |
| `leave.read` | Leave | View leave requests |
| `leave.approve` | Leave | Approve/reject leave |
| `reports.read` | Reports | Run/export reports |
| `roles.read` | RBAC | View roles/permissions |
| `roles.manage` | RBAC | Assign roles/permissions |
| `audit.read` | Audit | Read audit logs |
| `notifications.admin` | Notifications | Receive admin security alerts |

Employee self-service (own data) is authorized by identity, not broad `*.read` permissions:
- Own dashboard, history, schedule, correction create/cancel, own notifications.

---

## Default Role Mappings

| Role | Permissions |
|------|-------------|
| **SuperAdmin** | All permissions |
| **HrManager** | dashboard.read; employees.*; branches.read; departments.*; jobtitles.manage; devices.*; shifts.*; attendance.*; geofences.*; leave.*; reports.read; audit.read; notifications.admin; settings.update |
| **BranchManager** | dashboard.read; employees.read/update (branch scope); devices.read/approve/revoke (branch); shifts.read/assign (branch); attendance.read/monitor/approve/adjust (branch); geofences.read; leave.read/approve (branch); reports.read (branch); notifications.admin |
| **Supervisor** | dashboard.read; employees.read (assigned); attendance.read/monitor (assigned); shifts.read; leave.read; reports.read (assigned) |
| **Employee** | Self-service only (no admin permission codes) |
| **Auditor** | dashboard.read; employees.read; devices.read; shifts.read; attendance.read; reports.read; audit.read; leave.read |

Branch/department/employee scoping is applied in Application authorization handlers in addition to permission checks.

---

## Seed Requirement (Phase 2)

Insert all permission codes, system roles (`IsSystem = true`), and RolePermissions rows via migration or seed service. SuperAdmin user bootstrap via environment configuration.

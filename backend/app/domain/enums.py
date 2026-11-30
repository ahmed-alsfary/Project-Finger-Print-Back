from enum import Enum


class EmployeeStatus(str, Enum):
    ACTIVE = "Active"
    SUSPENDED = "Suspended"
    TERMINATED = "Terminated"


class SystemRole(str, Enum):
    SUPER_ADMIN = "SuperAdmin"
    HR_MANAGER = "HrManager"
    BRANCH_MANAGER = "BranchManager"
    SUPERVISOR = "Supervisor"
    EMPLOYEE = "Employee"
    AUDITOR = "Auditor"

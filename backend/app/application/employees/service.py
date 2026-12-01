from __future__ import annotations

import json
import math
from typing import Optional, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.domain.enums import EmployeeStatus, SystemRole
from app.infrastructure.database import models
from app.infrastructure.security.passwords import hash_password
from app.shared.errors import ConflictError, NotFoundError, ValidationAppError


class EmployeeService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_employees(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        status: Optional[str] = None,
        branch_id: Optional[str] = None,
        department_id: Optional[str] = None,
    ) -> Tuple[list, int]:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        query = select(models.Employee)
        count_query = select(func.count(models.Employee.id))

        if search:
            pattern = f"%{search}%"
            filt = or_(
                models.Employee.full_name.ilike(pattern),
                models.Employee.employee_code.ilike(pattern),
                models.Employee.phone_number.ilike(pattern),
            )
            query = query.where(filt)
            count_query = count_query.where(filt)
        if status:
            query = query.where(models.Employee.status == status)
            count_query = count_query.where(models.Employee.status == status)
        if branch_id:
            query = query.where(models.Employee.branch_id == branch_id)
            count_query = count_query.where(models.Employee.branch_id == branch_id)
        if department_id:
            query = query.where(models.Employee.department_id == department_id)
            count_query = count_query.where(models.Employee.department_id == department_id)

        total = self.db.scalar(count_query) or 0
        items = self.db.scalars(
            query.order_by(models.Employee.full_name).offset((page - 1) * page_size).limit(page_size)
        ).all()
        return list(items), total

    def get(self, employee_id: str) -> models.Employee:
        employee = self.db.get(models.Employee, employee_id)
        if employee is None:
            raise NotFoundError("Employee not found")
        return employee

    def create(self, data, actor_user_id: Optional[str] = None) -> models.Employee:
        self._assert_unique(data.phone_number, data.employee_code)
        self._assert_fk(data.branch_id, data.department_id, data.job_title_id)

        user = models.User(
            phone_number=data.phone_number,
            full_name=data.full_name,
            preferred_language=data.preferred_language,
            password_hash=hash_password(data.password),
            is_active=True,
        )
        self.db.add(user)
        self.db.flush()

        role = self.db.scalar(select(models.Role).where(models.Role.name == SystemRole.EMPLOYEE.value))
        if role:
            self.db.add(models.UserRole(user_id=user.id, role_id=role.id))

        employee = models.Employee(
            user_id=user.id,
            employee_code=data.employee_code,
            full_name=data.full_name,
            phone_number=data.phone_number,
            department_id=data.department_id,
            branch_id=data.branch_id,
            job_title_id=data.job_title_id,
            status=EmployeeStatus.ACTIVE.value,
            hire_date=data.hire_date,
            notes=data.notes,
            created_by=actor_user_id,
            updated_by=actor_user_id,
        )
        self.db.add(employee)
        self.db.flush()
        self._audit(actor_user_id, "employee.create", employee.id, None, self._snapshot(employee))
        self.db.commit()
        self.db.refresh(employee)
        return employee

    def update(self, employee_id: str, data, actor_user_id: Optional[str] = None) -> models.Employee:
        employee = self.get(employee_id)
        original = self._snapshot(employee)
        payload = data.model_dump(exclude_unset=True)
        new_password = payload.pop("password", None)

        new_phone = payload.get("phone_number", employee.phone_number)
        new_code = payload.get("employee_code", employee.employee_code)
        if new_phone != employee.phone_number or new_code != employee.employee_code:
            self._assert_unique(new_phone, new_code, exclude_employee_id=employee.id)

        self._assert_fk(
            payload.get("branch_id", employee.branch_id),
            payload.get("department_id", employee.department_id),
            payload.get("job_title_id", employee.job_title_id),
        )

        for field, value in payload.items():
            setattr(employee, field, value)
        if new_password:
            user = self.db.get(models.User, employee.user_id)
            if user is not None:
                user.password_hash = hash_password(new_password)

        employee.updated_by = actor_user_id
        user = employee.user or self.db.get(models.User, employee.user_id)
        if user:
            if "full_name" in payload:
                user.full_name = payload["full_name"]
            if "phone_number" in payload:
                user.phone_number = payload["phone_number"]

        self._audit(actor_user_id, "employee.update", employee.id, original, self._snapshot(employee))
        self.db.commit()
        self.db.refresh(employee)
        return employee

    def activate(self, employee_id: str, actor_user_id: Optional[str] = None) -> models.Employee:
        return self._set_status(employee_id, EmployeeStatus.ACTIVE, actor_user_id, activate_user=True)

    def suspend(self, employee_id: str, actor_user_id: Optional[str] = None) -> models.Employee:
        return self._set_status(employee_id, EmployeeStatus.SUSPENDED, actor_user_id, activate_user=False)

    def terminate(self, employee_id: str, actor_user_id: Optional[str] = None) -> models.Employee:
        return self._set_status(employee_id, EmployeeStatus.TERMINATED, actor_user_id, activate_user=False)

    def _set_status(
        self,
        employee_id: str,
        status: EmployeeStatus,
        actor_user_id: Optional[str],
        *,
        activate_user: bool,
    ) -> models.Employee:
        employee = self.get(employee_id)
        original = self._snapshot(employee)
        employee.status = status.value
        employee.updated_by = actor_user_id
        user = self.db.get(models.User, employee.user_id)
        if user:
            user.is_active = activate_user
        self._audit(actor_user_id, f"employee.{status.value.lower()}", employee.id, original, self._snapshot(employee))
        self.db.commit()
        self.db.refresh(employee)
        return employee

    def _assert_unique(
        self, phone: str, code: str, exclude_employee_id: Optional[str] = None
    ) -> None:
        phone_q = select(models.Employee).where(models.Employee.phone_number == phone)
        code_q = select(models.Employee).where(models.Employee.employee_code == code)
        if exclude_employee_id:
            phone_q = phone_q.where(models.Employee.id != exclude_employee_id)
            code_q = code_q.where(models.Employee.id != exclude_employee_id)
        if self.db.scalar(phone_q):
            raise ConflictError("Phone number already exists", code="PHONE_EXISTS")
        if self.db.scalar(code_q):
            raise ConflictError("Employee code already exists", code="EMPLOYEE_CODE_EXISTS")

    def _assert_fk(
        self,
        branch_id: Optional[str],
        department_id: Optional[str],
        job_title_id: Optional[str],
    ) -> None:
        if branch_id and self.db.get(models.Branch, branch_id) is None:
            raise ValidationAppError("Invalid branch_id")
        if department_id and self.db.get(models.Department, department_id) is None:
            raise ValidationAppError("Invalid department_id")
        if job_title_id and self.db.get(models.JobTitle, job_title_id) is None:
            raise ValidationAppError("Invalid job_title_id")

    def _snapshot(self, employee: models.Employee) -> dict:
        return {
            "id": employee.id,
            "employee_code": employee.employee_code,
            "full_name": employee.full_name,
            "phone_number": employee.phone_number,
            "status": employee.status,
            "branch_id": employee.branch_id,
            "department_id": employee.department_id,
        }

    def _audit(
        self,
        actor_user_id: Optional[str],
        action: str,
        entity_id: str,
        original: Optional[dict],
        new: Optional[dict],
    ) -> None:
        self.db.add(
            models.AuditLog(
                actor_user_id=actor_user_id,
                action=action,
                entity_type="Employee",
                entity_id=entity_id,
                original_value_json=json.dumps(original) if original else None,
                new_value_json=json.dumps(new) if new else None,
            )
        )


def page_total(total_count: int, page_size: int) -> int:
    return max(1, math.ceil(total_count / page_size)) if total_count else 0

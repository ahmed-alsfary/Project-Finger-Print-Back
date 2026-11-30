from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps.auth import CurrentUser, require_permissions
from app.application.common.schemas import Page
from app.application.employees.schemas import EmployeeCreate, EmployeeResponse, EmployeeUpdate
from app.application.employees.service import EmployeeService, page_total
from app.infrastructure.database.session import get_db

router = APIRouter()


def _service(db: Session = Depends(get_db)) -> EmployeeService:
    return EmployeeService(db)


@router.get("", response_model=Page[EmployeeResponse])
def list_employees(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    status: Optional[str] = None,
    branch_id: Optional[str] = None,
    department_id: Optional[str] = None,
    _: CurrentUser = Depends(require_permissions("employees.read")),
    service: EmployeeService = Depends(_service),
):
    items, total = service.list_employees(
        page=page,
        page_size=page_size,
        search=search,
        status=status,
        branch_id=branch_id,
        department_id=department_id,
    )
    return Page(
        items=[EmployeeResponse.model_validate(i) for i in items],
        page=page,
        page_size=page_size,
        total_count=total,
        total_pages=page_total(total, page_size),
    )


@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(
    employee_id: str,
    _: CurrentUser = Depends(require_permissions("employees.read")),
    service: EmployeeService = Depends(_service),
):
    return EmployeeResponse.model_validate(service.get(employee_id))


@router.post("", response_model=EmployeeResponse, status_code=201)
def create_employee(
    body: EmployeeCreate,
    user: CurrentUser = Depends(require_permissions("employees.create")),
    service: EmployeeService = Depends(_service),
):
    return EmployeeResponse.model_validate(service.create(body, actor_user_id=user.id))


@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: str,
    body: EmployeeUpdate,
    user: CurrentUser = Depends(require_permissions("employees.update")),
    service: EmployeeService = Depends(_service),
):
    return EmployeeResponse.model_validate(service.update(employee_id, body, actor_user_id=user.id))


@router.post("/{employee_id}/activate", response_model=EmployeeResponse)
def activate_employee(
    employee_id: str,
    user: CurrentUser = Depends(require_permissions("employees.update")),
    service: EmployeeService = Depends(_service),
):
    return EmployeeResponse.model_validate(service.activate(employee_id, actor_user_id=user.id))


@router.post("/{employee_id}/suspend", response_model=EmployeeResponse)
def suspend_employee(
    employee_id: str,
    user: CurrentUser = Depends(require_permissions("employees.update")),
    service: EmployeeService = Depends(_service),
):
    return EmployeeResponse.model_validate(service.suspend(employee_id, actor_user_id=user.id))


@router.delete("/{employee_id}", response_model=EmployeeResponse)
def terminate_employee(
    employee_id: str,
    user: CurrentUser = Depends(require_permissions("employees.delete")),
    service: EmployeeService = Depends(_service),
):
    return EmployeeResponse.model_validate(service.terminate(employee_id, actor_user_id=user.id))

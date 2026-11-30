from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps.auth import CurrentUser, require_permissions
from app.infrastructure.database import models
from app.infrastructure.database.session import get_db
from app.shared.errors import ConflictError, NotFoundError

router = APIRouter()


class BranchCreate(BaseModel):
    code: str = Field(..., max_length=50)
    name_ar: str
    name_en: str
    address: Optional[str] = None


class BranchResponse(BaseModel):
    id: str
    code: str
    name_ar: str
    name_en: str
    address: Optional[str] = None
    is_active: bool

    model_config = {"from_attributes": True}


class DepartmentCreate(BaseModel):
    code: str
    name_ar: str
    name_en: str
    branch_id: Optional[str] = None


class DepartmentResponse(BaseModel):
    id: str
    code: str
    name_ar: str
    name_en: str
    branch_id: Optional[str] = None
    is_active: bool

    model_config = {"from_attributes": True}


class JobTitleCreate(BaseModel):
    code: str
    name_ar: str
    name_en: str


class JobTitleResponse(BaseModel):
    id: str
    code: str
    name_ar: str
    name_en: str
    is_active: bool

    model_config = {"from_attributes": True}


@router.get("/branches", response_model=List[BranchResponse])
def list_branches(
    _: CurrentUser = Depends(require_permissions("branches.read")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(models.Branch).order_by(models.Branch.code)).all()
    return [BranchResponse.model_validate(r) for r in rows]


@router.post("/branches", response_model=BranchResponse, status_code=201)
def create_branch(
    body: BranchCreate,
    _: CurrentUser = Depends(require_permissions("branches.manage")),
    db: Session = Depends(get_db),
):
    if db.scalar(select(models.Branch).where(models.Branch.code == body.code)):
        raise ConflictError("Branch code already exists")
    row = models.Branch(**body.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return BranchResponse.model_validate(row)


@router.get("/departments", response_model=List[DepartmentResponse])
def list_departments(
    _: CurrentUser = Depends(require_permissions("departments.read")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(models.Department).order_by(models.Department.code)).all()
    return [DepartmentResponse.model_validate(r) for r in rows]


@router.post("/departments", response_model=DepartmentResponse, status_code=201)
def create_department(
    body: DepartmentCreate,
    _: CurrentUser = Depends(require_permissions("departments.manage")),
    db: Session = Depends(get_db),
):
    if body.branch_id and db.get(models.Branch, body.branch_id) is None:
        raise NotFoundError("Branch not found")
    if db.scalar(select(models.Department).where(models.Department.code == body.code)):
        raise ConflictError("Department code already exists")
    row = models.Department(**body.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return DepartmentResponse.model_validate(row)


@router.get("/job-titles", response_model=List[JobTitleResponse])
def list_job_titles(
    _: CurrentUser = Depends(require_permissions("jobtitles.manage")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(models.JobTitle).order_by(models.JobTitle.code)).all()
    return [JobTitleResponse.model_validate(r) for r in rows]


@router.post("/job-titles", response_model=JobTitleResponse, status_code=201)
def create_job_title(
    body: JobTitleCreate,
    _: CurrentUser = Depends(require_permissions("jobtitles.manage")),
    db: Session = Depends(get_db),
):
    if db.scalar(select(models.JobTitle).where(models.JobTitle.code == body.code)):
        raise ConflictError("Job title code already exists")
    row = models.JobTitle(**body.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return JobTitleResponse.model_validate(row)

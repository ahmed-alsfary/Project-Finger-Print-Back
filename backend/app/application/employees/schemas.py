from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.domain.enums import EmployeeStatus


class EmployeeCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=200)
    phone_number: str = Field(..., min_length=8, max_length=32)
    employee_code: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=8, max_length=128)
    department_id: Optional[str] = None
    branch_id: Optional[str] = None
    job_title_id: Optional[str] = None
    hire_date: date
    notes: Optional[str] = None
    preferred_language: str = "ar"


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=200)
    phone_number: Optional[str] = Field(None, min_length=8, max_length=32)
    employee_code: Optional[str] = Field(None, min_length=1, max_length=50)
    password: Optional[str] = Field(None, min_length=8, max_length=128)
    department_id: Optional[str] = None
    branch_id: Optional[str] = None
    job_title_id: Optional[str] = None
    hire_date: Optional[date] = None
    notes: Optional[str] = None
    profile_image_url: Optional[str] = None


class EmployeeResponse(BaseModel):
    id: str
    user_id: str
    employee_code: str
    full_name: str
    phone_number: str
    department_id: Optional[str] = None
    branch_id: Optional[str] = None
    job_title_id: Optional[str] = None
    status: EmployeeStatus
    hire_date: date
    profile_image_url: Optional[str] = None
    notes: Optional[str] = None
    created_at_utc: datetime
    updated_at_utc: datetime

    model_config = {"from_attributes": True}

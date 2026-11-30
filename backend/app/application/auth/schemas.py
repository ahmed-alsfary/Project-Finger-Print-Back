from typing import List, Optional

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    phone_number: str = Field(..., min_length=8, max_length=32)


class LoginResponse(BaseModel):
    challenge_id: str
    expires_in_seconds: int
    masked_destination: str


class DeviceMeta(BaseModel):
    device_id: Optional[str] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    os_name: Optional[str] = None
    os_version: Optional[str] = None
    app_version: Optional[str] = None
    public_key: Optional[str] = None
    attestation_token: Optional[str] = None


class VerifyOtpRequest(BaseModel):
    challenge_id: str
    otp: str = Field(..., min_length=4, max_length=10)
    device: Optional[DeviceMeta] = None


class AdminLoginRequest(BaseModel):
    email_or_phone: str
    password: str = Field(..., min_length=8)


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class UserBrief(BaseModel):
    id: str
    full_name: str
    roles: List[str]
    permissions: List[str]


class EmployeeBrief(BaseModel):
    id: str
    employee_code: str
    branch_id: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in_seconds: int
    requires_device_registration: bool = False
    registration_status: Optional[str] = None
    user: UserBrief
    employee: Optional[EmployeeBrief] = None

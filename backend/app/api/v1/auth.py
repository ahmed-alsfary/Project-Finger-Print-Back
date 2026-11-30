from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.application.auth.schemas import (
    AdminLoginRequest,
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    RefreshRequest,
    TokenResponse,
    VerifyOtpRequest,
)
from app.application.auth.service import AuthService
from app.application.common.schemas import MessageResponse
from app.api.deps.auth import CurrentUser, get_current_user
from app.config import Settings, get_settings
from app.infrastructure.database.session import get_db

router = APIRouter()


def _auth_service(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> AuthService:
    return AuthService(db, settings)


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest, service: AuthService = Depends(_auth_service)):
    challenge_id, expires, masked = service.request_otp(body.phone_number)
    return LoginResponse(
        challenge_id=challenge_id,
        expires_in_seconds=expires,
        masked_destination=masked,
    )


@router.post("/verify-otp", response_model=TokenResponse)
def verify_otp(
    body: VerifyOtpRequest,
    request: Request,
    service: AuthService = Depends(_auth_service),
):
    client_ip = request.client.host if request.client else None
    result = service.verify_otp(body.challenge_id, body.otp, client_ip=client_ip)
    return TokenResponse(**result)


@router.post("/admin/login", response_model=TokenResponse)
def admin_login(
    body: AdminLoginRequest,
    request: Request,
    service: AuthService = Depends(_auth_service),
):
    client_ip = request.client.host if request.client else None
    result = service.admin_login(body.email_or_phone, body.password, client_ip=client_ip)
    return TokenResponse(**result)


@router.post("/refresh-token", response_model=TokenResponse)
def refresh_token(
    body: RefreshRequest,
    request: Request,
    service: AuthService = Depends(_auth_service),
):
    client_ip = request.client.host if request.client else None
    result = service.refresh(body.refresh_token, client_ip=client_ip)
    return TokenResponse(**result)


@router.post("/logout", response_model=MessageResponse)
def logout(
    body: LogoutRequest,
    _: CurrentUser = Depends(get_current_user),
    service: AuthService = Depends(_auth_service),
):
    service.logout(body.refresh_token)
    return MessageResponse(message="Logged out")

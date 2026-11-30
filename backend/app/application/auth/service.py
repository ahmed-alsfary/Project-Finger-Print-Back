from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import Settings
from app.domain.enums import EmployeeStatus
from app.infrastructure.database import models
from app.infrastructure.otp.service import (
    LoggingSmsSender,
    SmsSender,
    generate_otp_code,
    hash_otp,
    verify_otp,
)
from app.infrastructure.security.jwt_tokens import (
    create_access_token,
    create_refresh_token_value,
)
from app.infrastructure.security.passwords import hash_refresh_token, verify_password
from app.shared.errors import ForbiddenError, NotFoundError, UnauthorizedError, ValidationAppError


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def mask_phone(phone: str) -> str:
    if len(phone) <= 6:
        return "*" * len(phone)
    return phone[:4] + "****" + phone[-4:]


class AuthService:
    def __init__(self, db: Session, settings: Settings, sms_sender: Optional[SmsSender] = None) -> None:
        self.db = db
        self.settings = settings
        self.sms = sms_sender or LoggingSmsSender()

    def request_otp(self, phone_number: str) -> Tuple[str, int, str]:
        user = self.db.scalar(
            select(models.User)
            .options(selectinload(models.User.employee))
            .where(models.User.phone_number == phone_number)
        )
        if user is None or not user.is_active:
            raise NotFoundError("User not found for this phone number", code="USER_NOT_FOUND")

        if user.employee and user.employee.status != EmployeeStatus.ACTIVE.value:
            raise ForbiddenError("Employee account is not active", code="EMPLOYEE_INACTIVE")

        self._ensure_not_locked(user)

        code = generate_otp_code()
        challenge = models.OtpChallenge(
            phone_number=phone_number,
            code_hash=hash_otp(code),
            expires_at_utc=_utcnow() + timedelta(seconds=self.settings.otp_expire_seconds),
        )
        self.db.add(challenge)
        self.db.commit()
        self.db.refresh(challenge)

        self.sms.send(phone_number, f"Your attendance OTP is {code}")
        return challenge.id, self.settings.otp_expire_seconds, mask_phone(phone_number)

    def verify_otp(self, challenge_id: str, otp: str, client_ip: Optional[str] = None) -> dict:
        challenge = self.db.get(models.OtpChallenge, challenge_id)
        if challenge is None:
            raise NotFoundError("OTP challenge not found", code="OTP_NOT_FOUND")
        if challenge.consumed_at_utc is not None:
            raise ValidationAppError("OTP already used")
        if challenge.expires_at_utc.replace(tzinfo=timezone.utc) < _utcnow():
            raise ValidationAppError("OTP expired")

        if challenge.attempt_count >= self.settings.max_otp_attempts:
            raise ForbiddenError("Too many OTP attempts", code="OTP_LOCKED")

        if not verify_otp(otp, challenge.code_hash):
            challenge.attempt_count += 1
            self.db.commit()
            raise UnauthorizedError("Invalid OTP", code="OTP_INVALID")

        challenge.consumed_at_utc = _utcnow()
        user = self._load_user_by_phone(challenge.phone_number)
        self._ensure_active(user)
        user.failed_login_count = 0
        user.lockout_end_utc = None
        user.last_login_at_utc = _utcnow()
        tokens = self._issue_tokens(user, client_ip)
        self.db.commit()
        return tokens

    def admin_login(self, email_or_phone: str, password: str, client_ip: Optional[str] = None) -> dict:
        user = self.db.scalar(
            select(models.User)
            .options(
                selectinload(models.User.employee),
                selectinload(models.User.user_roles).selectinload(models.UserRole.role).selectinload(
                    models.Role.role_permissions
                ).selectinload(models.RolePermission.permission),
            )
            .where(
                (models.User.email == email_or_phone) | (models.User.phone_number == email_or_phone)
            )
        )
        if user is None:
            raise UnauthorizedError("Invalid credentials")

        self._ensure_not_locked(user)
        if not user.password_hash or not verify_password(password, user.password_hash):
            self._register_failed_login(user)
            raise UnauthorizedError("Invalid credentials")

        self._ensure_active(user)
        user.failed_login_count = 0
        user.lockout_end_utc = None
        user.last_login_at_utc = _utcnow()
        tokens = self._issue_tokens(user, client_ip)
        self.db.commit()
        return tokens

    def refresh(self, refresh_token: str, client_ip: Optional[str] = None) -> dict:
        token_hash = hash_refresh_token(refresh_token)
        stored = self.db.scalar(
            select(models.RefreshToken).where(models.RefreshToken.token_hash == token_hash)
        )
        if stored is None:
            raise UnauthorizedError("Invalid refresh token")

        if stored.revoked_at_utc is not None:
            self._revoke_family(stored.family_id)
            self.db.commit()
            raise UnauthorizedError("Refresh token reuse detected")

        if stored.expires_at_utc.replace(tzinfo=timezone.utc) < _utcnow():
            raise UnauthorizedError("Refresh token expired")

        user = self._load_user(stored.user_id)
        self._ensure_active(user)

        stored.revoked_at_utc = _utcnow()
        new_tokens = self._issue_tokens(user, client_ip, family_id=stored.family_id)
        new_row = self.db.scalar(
            select(models.RefreshToken).where(models.RefreshToken.token_hash == new_tokens["_refresh_hash"])
        )
        if new_row:
            stored.replaced_by_token_id = new_row.id
        self.db.commit()
        new_tokens.pop("_refresh_hash", None)
        return new_tokens

    def logout(self, refresh_token: str) -> None:
        token_hash = hash_refresh_token(refresh_token)
        stored = self.db.scalar(
            select(models.RefreshToken).where(models.RefreshToken.token_hash == token_hash)
        )
        if stored and stored.revoked_at_utc is None:
            stored.revoked_at_utc = _utcnow()
            self.db.commit()


    def _issue_tokens(
        self, user: models.User, client_ip: Optional[str], family_id: Optional[str] = None
    ) -> dict:
        roles, permissions = self._roles_and_permissions(user)
        employee = user.employee
        access = create_access_token(
            user_id=user.id,
            employee_id=employee.id if employee else None,
            roles=roles,
            permissions=permissions,
        )
        raw_refresh = create_refresh_token_value()
        family = family_id or str(uuid4())
        refresh_hash = hash_refresh_token(raw_refresh)
        row = models.RefreshToken(
            user_id=user.id,
            token_hash=refresh_hash,
            family_id=family,
            expires_at_utc=_utcnow() + timedelta(days=self.settings.refresh_token_days),
            created_by_ip=client_ip,
        )
        self.db.add(row)
        self.db.flush()

        return {
            "access_token": access,
            "refresh_token": raw_refresh,
            "expires_in_seconds": self.settings.access_token_minutes * 60,
            "requires_device_registration": False,
            "registration_status": None,
            "user": {
                "id": user.id,
                "full_name": user.full_name,
                "roles": roles,
                "permissions": permissions,
            },
            "employee": (
                {
                    "id": employee.id,
                    "employee_code": employee.employee_code,
                    "branch_id": employee.branch_id,
                }
                if employee
                else None
            ),
            "_refresh_hash": refresh_hash,
        }

    def _roles_and_permissions(self, user: models.User) -> Tuple[List[str], List[str]]:
        roles: List[str] = []
        permissions: set[str] = set()
        for ur in user.user_roles:
            roles.append(ur.role.name)
            for rp in ur.role.role_permissions:
                permissions.add(rp.permission.code)
        return roles, sorted(permissions)

    def _load_user_by_phone(self, phone: str) -> models.User:
        user = self.db.scalar(
            select(models.User)
            .options(
                selectinload(models.User.employee),
                selectinload(models.User.user_roles)
                .selectinload(models.UserRole.role)
                .selectinload(models.Role.role_permissions)
                .selectinload(models.RolePermission.permission),
            )
            .where(models.User.phone_number == phone)
        )
        if user is None:
            raise NotFoundError("User not found")
        return user

    def _load_user(self, user_id: str) -> models.User:
        user = self.db.scalar(
            select(models.User)
            .options(
                selectinload(models.User.employee),
                selectinload(models.User.user_roles)
                .selectinload(models.UserRole.role)
                .selectinload(models.Role.role_permissions)
                .selectinload(models.RolePermission.permission),
            )
            .where(models.User.id == user_id)
        )
        if user is None:
            raise NotFoundError("User not found")
        return user

    def _ensure_active(self, user: models.User) -> None:
        if not user.is_active:
            raise ForbiddenError("User is inactive", code="USER_INACTIVE")
        if user.employee and user.employee.status != EmployeeStatus.ACTIVE.value:
            raise ForbiddenError("Employee account is not active", code="EMPLOYEE_INACTIVE")

    def _ensure_not_locked(self, user: models.User) -> None:
        if user.lockout_end_utc and user.lockout_end_utc.replace(tzinfo=timezone.utc) > _utcnow():
            raise ForbiddenError("Account temporarily locked", code="ACCOUNT_LOCKED")

    def _register_failed_login(self, user: models.User) -> None:
        user.failed_login_count += 1
        if user.failed_login_count >= self.settings.max_failed_logins:
            user.lockout_end_utc = _utcnow() + timedelta(minutes=self.settings.lockout_minutes)
            user.failed_login_count = 0
        self.db.commit()

    def _revoke_family(self, family_id: str) -> None:
        tokens = self.db.scalars(
            select(models.RefreshToken).where(models.RefreshToken.family_id == family_id)
        ).all()
        now = _utcnow()
        for token in tokens:
            token.revoked_at_utc = now

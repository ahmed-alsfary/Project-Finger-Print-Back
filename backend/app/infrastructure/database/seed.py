from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.domain.enums import EmployeeStatus, SystemRole
from app.domain.permissions import ALL_PERMISSIONS, ROLE_PERMISSIONS
from app.infrastructure.database import models
from app.infrastructure.security.passwords import hash_password


def seed_database(db: Session) -> None:
    settings = get_settings()
    _seed_permissions(db)
    _seed_roles(db)
    _seed_settings(db, settings)
    _seed_admin(db, settings)
    db.commit()


def _seed_permissions(db: Session) -> None:
    existing = {p.code for p in db.scalars(select(models.Permission)).all()}
    for code, module, description in ALL_PERMISSIONS:
        if code not in existing:
            db.add(models.Permission(code=code, module=module, description=description))
    db.flush()


def _seed_roles(db: Session) -> None:
    permissions = {p.code: p for p in db.scalars(select(models.Permission)).all()}
    for role_enum in SystemRole:
        role = db.scalar(select(models.Role).where(models.Role.name == role_enum.value))
        if role is None:
            role = models.Role(
                name=role_enum.value,
                description=f"System role {role_enum.value}",
                is_system=True,
            )
            db.add(role)
            db.flush()

        desired = set(ROLE_PERMISSIONS.get(role_enum, []))
        current = {rp.permission.code for rp in role.role_permissions}
        for code in desired - current:
            perm = permissions.get(code)
            if perm:
                db.add(models.RolePermission(role_id=role.id, permission_id=perm.id))
    db.flush()


def _seed_settings(db: Session, settings) -> None:
    row = db.scalar(select(models.SystemSettings).limit(1))
    if row is None:
        db.add(
            models.SystemSettings(
                organization_name=settings.organization_name,
                timezone_id=settings.timezone_id,
                default_language=settings.default_language,
                geofence_enforced=True,
                max_otp_attempts=settings.max_otp_attempts,
                access_token_minutes=settings.access_token_minutes,
                refresh_token_days=settings.refresh_token_days,
            )
        )
        db.flush()
    else:
        # Keep attendance location checks enabled for fingerprint punches.
        if not row.geofence_enforced:
            row.geofence_enforced = True
            db.flush()


def _seed_admin(db: Session, settings) -> None:
    user = db.scalar(select(models.User).where(models.User.phone_number == settings.bootstrap_admin_phone))
    if user is None:
        user = models.User(
            phone_number=settings.bootstrap_admin_phone,
            email=settings.bootstrap_admin_email,
            password_hash=hash_password(settings.bootstrap_admin_password),
            full_name=settings.bootstrap_admin_name,
            is_active=True,
            preferred_language=settings.default_language,
        )
        db.add(user)
        db.flush()

        employee = models.Employee(
            user_id=user.id,
            employee_code="ADMIN001",
            full_name=settings.bootstrap_admin_name,
            phone_number=settings.bootstrap_admin_phone,
            status=EmployeeStatus.ACTIVE.value,
            hire_date=date.today(),
        )
        db.add(employee)
        db.flush()

        role = db.scalar(select(models.Role).where(models.Role.name == SystemRole.SUPER_ADMIN.value))
        if role:
            db.add(models.UserRole(user_id=user.id, role_id=role.id))
        db.flush()

"""Compact routers for devices, shifts, attendance, corrections, reports (Phases 3–9)."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps.auth import CurrentUser, get_current_user, require_permissions
from app.application.ops.service import OpsService
from app.infrastructure.database import models
from app.infrastructure.database.session import get_db
from app.shared.errors import ForbiddenError, ValidationAppError

router = APIRouter()


def ops(db: Session = Depends(get_db)) -> OpsService:
    return OpsService(db)


def _emp_id(user: CurrentUser) -> str:
    if not user.employee_id:
        raise ForbiddenError("Employee profile required")
    return user.employee_id


# ---- schemas (minimal) ----
class DeviceIn(BaseModel):
    device_id: Optional[str] = None
    public_key: Optional[str] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    os_name: Optional[str] = None
    os_version: Optional[str] = None
    app_version: Optional[str] = None
    attestation_result: Optional[str] = "Skipped"


class ShiftIn(BaseModel):
    name: str
    code: str
    shift_type: str = "Fixed"
    start_time: str
    end_time: str
    break_duration_minutes: int = 0
    grace_period_minutes: int = 10
    early_check_in_window_minutes: int = 30
    late_check_in_limit_minutes: Optional[int] = None
    early_departure_allowance_minutes: int = 0
    is_overnight: bool = False
    overtime_policy_json: Optional[str] = None
    applicable_days: str = "0,1,2,3,4,5,6"
    status: str = "Active"


class AssignIn(BaseModel):
    shift_id: str
    employee_ids: List[str] = []
    employee_id: Optional[str] = None
    department_id: Optional[str] = None
    branch_id: Optional[str] = None
    effective_from: date
    effective_to: Optional[date] = None
    priority: int = 0


class PunchIn(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    gps_accuracy_meters: Optional[float] = Field(None, ge=0)
    mock_location_suspected: bool = False
    client_request_id: Optional[str] = None


class CorrectionIn(BaseModel):
    attendance_date: date
    attendance_record_id: Optional[str] = None
    requested_check_in_at_utc: Optional[datetime] = None
    requested_check_out_at_utc: Optional[datetime] = None
    reason_code: str
    reason_text: Optional[str] = None


class AdjustIn(BaseModel):
    check_in_at_utc: Optional[datetime] = None
    check_out_at_utc: Optional[datetime] = None
    status: Optional[str] = None
    notes: Optional[str] = None
    reason: str = Field(..., min_length=3)


class GeofenceIn(BaseModel):
    branch_id: str
    name: str
    latitude: float
    longitude: float
    radius_meters: int = 150
    is_enabled: bool = True


class ReviewIn(BaseModel):
    notes: str = ""


class FcmIn(BaseModel):
    token: str


# ---- devices ----
@router.post("/auth/register-device")
def register_device(
    body: DeviceIn,
    user: CurrentUser = Depends(get_current_user),
    service: OpsService = Depends(ops),
):
    d = service.register_device(_emp_id(user), body.model_dump(), actor=user.id)
    return {"id": d.id, "status": d.status, "employee_id": d.employee_id}


@router.get("/devices")
def list_devices(
    status: Optional[str] = None,
    _: CurrentUser = Depends(require_permissions("devices.read")),
    db: Session = Depends(get_db),
):
    q = select(models.Device)
    if status:
        q = q.where(models.Device.status == status)
    return [
        {
            "id": d.id,
            "employee_id": d.employee_id,
            "status": d.status,
            "model": d.model,
            "os_name": d.os_name,
            "registered_at_utc": d.registered_at_utc,
        }
        for d in db.scalars(q.order_by(models.Device.registered_at_utc.desc())).all()
    ]


@router.get("/devices/pending")
def pending_devices(_: CurrentUser = Depends(require_permissions("devices.approve")), db: Session = Depends(get_db)):
    rows = db.scalars(select(models.Device).where(models.Device.status == "Pending")).all()
    return [{"id": d.id, "employee_id": d.employee_id, "model": d.model} for d in rows]


@router.post("/devices/{device_id}/approve")
def approve_device(device_id: str, user: CurrentUser = Depends(require_permissions("devices.approve")), service: OpsService = Depends(ops)):
    d = service.approve_device(device_id, user.id)
    return {"id": d.id, "status": d.status}


@router.post("/devices/{device_id}/reject")
def reject_device(device_id: str, body: ReviewIn, user: CurrentUser = Depends(require_permissions("devices.approve")), service: OpsService = Depends(ops)):
    d = service.reject_device(device_id, user.id, body.notes)
    return {"id": d.id, "status": d.status}


@router.post("/devices/{device_id}/revoke")
def revoke_device(device_id: str, body: ReviewIn, user: CurrentUser = Depends(require_permissions("devices.revoke")), service: OpsService = Depends(ops)):
    d = service.revoke_device(device_id, user.id, body.notes)
    return {"id": d.id, "status": d.status}


@router.get("/devices/security-events")
def security_events(_: CurrentUser = Depends(require_permissions("devices.read")), db: Session = Depends(get_db)):
    rows = db.scalars(select(models.DeviceSecurityEvent).order_by(models.DeviceSecurityEvent.created_at_utc.desc()).limit(100)).all()
    return [{"id": e.id, "event_type": e.event_type, "message": e.message, "employee_id": e.employee_id, "created_at_utc": e.created_at_utc} for e in rows]


@router.post("/employees/{employee_id}/reset-device")
def reset_device(employee_id: str, user: CurrentUser = Depends(require_permissions("devices.revoke")), service: OpsService = Depends(ops), db: Session = Depends(get_db)):
    emp = db.get(models.Employee, employee_id)
    if not emp or not emp.current_device_id:
        return {"message": "No active device"}
    d = service.revoke_device(emp.current_device_id, user.id, "Admin reset")
    return {"id": d.id, "status": d.status}


# ---- shifts ----
@router.get("/shifts")
def list_shifts(_: CurrentUser = Depends(require_permissions("shifts.read")), db: Session = Depends(get_db)):
    return [
        {"id": s.id, "name": s.name, "code": s.code, "start_time": s.start_time, "end_time": s.end_time, "is_overnight": s.is_overnight, "status": s.status}
        for s in db.scalars(select(models.Shift).order_by(models.Shift.code)).all()
    ]


@router.post("/shifts")
def create_shift(body: ShiftIn, user: CurrentUser = Depends(require_permissions("shifts.create")), service: OpsService = Depends(ops)):
    s = service.create_shift(body.model_dump(), user.id)
    return {"id": s.id, "code": s.code}


@router.put("/shifts/{shift_id}")
def update_shift(shift_id: str, body: ShiftIn, user: CurrentUser = Depends(require_permissions("shifts.update")), service: OpsService = Depends(ops)):
    s = service.update_shift(shift_id, body.model_dump(), user.id)
    return {"id": s.id, "code": s.code}


@router.post("/shifts/assign")
def assign_shift(body: AssignIn, user: CurrentUser = Depends(require_permissions("shifts.assign")), service: OpsService = Depends(ops)):
    rows = service.assign_shift(body.model_dump(), user.id)
    return {"assigned": len(rows)}


@router.get("/shifts/my-schedule")
def my_schedule(
    from_date: date = Query(...),
    to_date: date = Query(...),
    user: CurrentUser = Depends(get_current_user),
    service: OpsService = Depends(ops),
):
    return service.my_schedule(_emp_id(user), from_date, to_date)


# ---- attendance ----
@router.post("/attendance/check-in")
def check_in(
    body: PunchIn,
    request: Request,
    user: CurrentUser = Depends(get_current_user),
    service: OpsService = Depends(ops),
    x_device_id: Optional[str] = Header(None, alias="X-Device-Id"),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
):
    return service.check_in(
        _emp_id(user),
        x_device_id,
        body.latitude,
        body.longitude,
        body.gps_accuracy_meters,
        idempotency_key or body.client_request_id,
        user.id,
        body.mock_location_suspected,
        request.client.host if request.client else None,
    )


@router.post("/attendance/check-out")
def check_out(
    body: PunchIn,
    request: Request,
    user: CurrentUser = Depends(get_current_user),
    service: OpsService = Depends(ops),
    x_device_id: Optional[str] = Header(None, alias="X-Device-Id"),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
):
    return service.check_out(
        _emp_id(user),
        x_device_id,
        body.latitude,
        body.longitude,
        body.gps_accuracy_meters,
        idempotency_key or body.client_request_id,
        user.id,
        body.mock_location_suspected,
        request.client.host if request.client else None,
    )


@router.get("/attendance/my-dashboard")
def my_dashboard(user: CurrentUser = Depends(get_current_user), service: OpsService = Depends(ops)):
    return service.dashboard(_emp_id(user))


@router.get("/attendance/my-history")
def my_history(
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = select(models.AttendanceRecord).where(models.AttendanceRecord.employee_id == _emp_id(user))
    if from_date:
        q = q.where(models.AttendanceRecord.work_date >= from_date)
    if to_date:
        q = q.where(models.AttendanceRecord.work_date <= to_date)
    rows = db.scalars(q.order_by(models.AttendanceRecord.work_date.desc()).limit(90)).all()
    return [
        {
            "id": r.id,
            "work_date": r.work_date,
            "status": r.status,
            "check_in_at_utc": r.check_in_at_utc,
            "check_out_at_utc": r.check_out_at_utc,
            "late_minutes": r.late_minutes,
            "worked_minutes": r.worked_minutes,
        }
        for r in rows
    ]


@router.get("/attendance")
def list_attendance(
    work_date: Optional[date] = None,
    status: Optional[str] = None,
    _: CurrentUser = Depends(require_permissions("attendance.read")),
    db: Session = Depends(get_db),
):
    q = select(models.AttendanceRecord)
    if work_date:
        q = q.where(models.AttendanceRecord.work_date == work_date)
    if status:
        q = q.where(models.AttendanceRecord.status == status)
    rows = db.scalars(q.order_by(models.AttendanceRecord.work_date.desc()).limit(200)).all()
    return [
        {
            "id": r.id,
            "employee_id": r.employee_id,
            "work_date": r.work_date,
            "status": r.status,
            "check_in_at_utc": r.check_in_at_utc,
            "check_out_at_utc": r.check_out_at_utc,
            "late_minutes": r.late_minutes,
            "location_validation_status": r.location_validation_status,
        }
        for r in rows
    ]


@router.put("/attendance/{record_id}")
def adjust(record_id: str, body: AdjustIn, user: CurrentUser = Depends(require_permissions("attendance.adjust")), service: OpsService = Depends(ops)):
    r = service.adjust_attendance(record_id, body.model_dump(), user.id)
    return {"id": r.id, "status": r.status}


# ---- corrections ----
@router.post("/attendance-requests")
def create_correction(body: CorrectionIn, user: CurrentUser = Depends(get_current_user), service: OpsService = Depends(ops)):
    row = service.create_correction(_emp_id(user), body.model_dump())
    return {"id": row.id, "status": row.status}


@router.get("/attendance-requests")
def list_corrections(
    status: Optional[str] = None,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = select(models.AttendanceCorrectionRequest)
    if "attendance.approve" not in user.permissions:
        q = q.where(models.AttendanceCorrectionRequest.employee_id == _emp_id(user))
    if status:
        q = q.where(models.AttendanceCorrectionRequest.status == status)
    rows = db.scalars(q.order_by(models.AttendanceCorrectionRequest.created_at_utc.desc()).limit(100)).all()
    return [{"id": r.id, "employee_id": r.employee_id, "attendance_date": r.attendance_date, "status": r.status, "reason_code": r.reason_code} for r in rows]


@router.post("/attendance-requests/{request_id}/approve")
def approve_correction(request_id: str, body: ReviewIn, user: CurrentUser = Depends(require_permissions("attendance.approve")), service: OpsService = Depends(ops)):
    r = service.decide_correction(request_id, True, user.id, body.notes)
    return {"id": r.id, "status": r.status}


@router.post("/attendance-requests/{request_id}/reject")
def reject_correction(request_id: str, body: ReviewIn, user: CurrentUser = Depends(require_permissions("attendance.approve")), service: OpsService = Depends(ops)):
    r = service.decide_correction(request_id, False, user.id, body.notes)
    return {"id": r.id, "status": r.status}


# ---- geofences ----
@router.get("/geofences")
def list_geofences(_: CurrentUser = Depends(require_permissions("geofences.read")), db: Session = Depends(get_db)):
    return [
        {"id": g.id, "branch_id": g.branch_id, "name": g.name, "latitude": g.latitude, "longitude": g.longitude, "radius_meters": g.radius_meters, "is_enabled": g.is_enabled}
        for g in db.scalars(select(models.Geofence)).all()
    ]


@router.post("/geofences")
def create_geofence(body: GeofenceIn, _: CurrentUser = Depends(require_permissions("geofences.manage")), service: OpsService = Depends(ops)):
    g = service.upsert_geofence(body.model_dump())
    return {"id": g.id}


@router.put("/geofences/{geofence_id}")
def update_geofence(geofence_id: str, body: GeofenceIn, _: CurrentUser = Depends(require_permissions("geofences.manage")), service: OpsService = Depends(ops)):
    g = service.upsert_geofence(body.model_dump(), geofence_id)
    return {"id": g.id}


# ---- notifications / fcm ----
@router.get("/notifications")
def notifications(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(models.Notification)
        .where(models.Notification.user_id == user.id)
        .order_by(models.Notification.created_at_utc.desc())
        .limit(50)
    ).all()
    return [
        {"id": n.id, "title_en": n.title_en, "title_ar": n.title_ar, "body_en": n.body_en, "is_read": n.is_read, "category": n.category, "created_at_utc": n.created_at_utc}
        for n in rows
    ]


@router.post("/notifications/{notification_id}/read")
def read_notification(notification_id: str, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.get(models.Notification, notification_id)
    if n and n.user_id == user.id:
        n.is_read = True
        db.commit()
    return {"ok": True}


@router.post("/notifications/device-token")
def register_fcm(body: FcmIn, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    exists = db.scalar(
        select(models.UserFcmToken).where(models.UserFcmToken.user_id == user.id, models.UserFcmToken.token == body.token)
    )
    if not exists:
        db.add(models.UserFcmToken(user_id=user.id, token=body.token))
        db.commit()
    return {"ok": True}


# ---- settings ----
class SettingsOut(BaseModel):
    organization_name: str
    timezone_id: str
    default_language: str
    geofence_enforced: bool
    selfie_required_on_check_in: bool
    selfie_required_on_check_out: bool


class SettingsPatch(BaseModel):
    organization_name: Optional[str] = None
    timezone_id: Optional[str] = None
    default_language: Optional[str] = None
    geofence_enforced: Optional[bool] = None
    selfie_required_on_check_in: Optional[bool] = None
    selfie_required_on_check_out: Optional[bool] = None


@router.get("/settings", response_model=SettingsOut)
def get_settings_row(
    _: CurrentUser = Depends(require_permissions("settings.update")),
    db: Session = Depends(get_db),
):
    row = db.scalar(select(models.SystemSettings).limit(1))
    if row is None:
        raise ValidationAppError("Settings missing")
    return SettingsOut(
        organization_name=row.organization_name,
        timezone_id=row.timezone_id,
        default_language=row.default_language,
        geofence_enforced=row.geofence_enforced,
        selfie_required_on_check_in=row.selfie_required_on_check_in,
        selfie_required_on_check_out=row.selfie_required_on_check_out,
    )


@router.patch("/settings", response_model=SettingsOut)
def patch_settings(
    body: SettingsPatch,
    _: CurrentUser = Depends(require_permissions("settings.update")),
    db: Session = Depends(get_db),
):
    row = db.scalar(select(models.SystemSettings).limit(1))
    if row is None:
        raise ValidationAppError("Settings missing")
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return SettingsOut(
        organization_name=row.organization_name,
        timezone_id=row.timezone_id,
        default_language=row.default_language,
        geofence_enforced=row.geofence_enforced,
        selfie_required_on_check_in=row.selfie_required_on_check_in,
        selfie_required_on_check_out=row.selfie_required_on_check_out,
    )


# ---- dashboard / reports / audit ----
@router.get("/dashboard/overview")
def overview(_: CurrentUser = Depends(require_permissions("dashboard.read")), service: OpsService = Depends(ops)):
    return service.overview()


@router.get("/reports/{kind}")
def reports(
    kind: str,
    date_from: date = Query(...),
    date_to: date = Query(...),
    branch_id: Optional[str] = None,
    department_id: Optional[str] = None,
    _: CurrentUser = Depends(require_permissions("reports.read")),
    service: OpsService = Depends(ops),
):
    allowed = {"daily-attendance", "monthly-attendance", "late-arrivals", "early-departures", "absences", "working-hours", "overtime"}
    if kind not in allowed:
        raise ValidationAppError("Unknown report")
    return {"kind": kind, "items": service.report_rows(kind, date_from, date_to, branch_id, department_id)}


@router.get("/audit-logs")
def audit_logs(
    entity_type: Optional[str] = None,
    _: CurrentUser = Depends(require_permissions("audit.read")),
    db: Session = Depends(get_db),
):
    q = select(models.AuditLog).order_by(models.AuditLog.created_at_utc.desc()).limit(200)
    if entity_type:
        q = select(models.AuditLog).where(models.AuditLog.entity_type == entity_type).order_by(models.AuditLog.created_at_utc.desc()).limit(200)
    return [
        {"id": a.id, "action": a.action, "entity_type": a.entity_type, "entity_id": a.entity_id, "actor_user_id": a.actor_user_id, "created_at_utc": a.created_at_utc}
        for a in db.scalars(q).all()
    ]

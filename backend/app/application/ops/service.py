"""Lean Phase 3–9 domain operations (devices, shifts, attendance, reports)."""
from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.domain.enums import EmployeeStatus
from app.infrastructure.database import models
from app.shared.errors import ConflictError, ForbiddenError, NotFoundError, ValidationAppError

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None  # type: ignore


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def parse_hhmm(value: str) -> Tuple[int, int, int]:
    parts = value.split(":")
    h, m = int(parts[0]), int(parts[1])
    s = int(parts[2]) if len(parts) > 2 else 0
    return h, m, s


class OpsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    # ----- helpers -----
    def _emp(self, employee_id: str) -> models.Employee:
        e = self.db.get(models.Employee, employee_id)
        if not e:
            raise NotFoundError("Employee not found")
        return e

    def _audit(self, actor: Optional[str], action: str, etype: str, eid: str, old=None, new=None, reason=None):
        self.db.add(
            models.AuditLog(
                actor_user_id=actor,
                action=action,
                entity_type=etype,
                entity_id=eid,
                original_value_json=json.dumps(old) if old else None,
                new_value_json=json.dumps(new) if new else None,
                reason=reason,
            )
        )

    def _notify(self, user_id: str, title_en: str, body_en: str, category: str, title_ar: str = "", body_ar: str = ""):
        self.db.add(
            models.Notification(
                user_id=user_id,
                title_ar=title_ar or title_en,
                title_en=title_en,
                body_ar=body_ar or body_en,
                body_en=body_en,
                category=category,
                sent_at_utc=utcnow(),
            )
        )

    def _tz(self):
        row = self.db.scalar(select(models.SystemSettings).limit(1))
        tz = (row.timezone_id if row else None) or self.settings.timezone_id
        if ZoneInfo is not None:
            try:
                return ZoneInfo(tz)
            except Exception:
                pass
        # lean fallback: Asia/Baghdad ≈ UTC+3
        return timezone(timedelta(hours=3))

    # ----- devices -----
    def register_device(self, employee_id: str, data: Dict[str, Any], actor: Optional[str] = None) -> models.Device:
        emp = self._emp(employee_id)
        if emp.status != EmployeeStatus.ACTIVE.value:
            raise ForbiddenError("Employee inactive", code="EMPLOYEE_INACTIVE")
        device_id = data.get("device_id") or None
        device = self.db.get(models.Device, device_id) if device_id else None
        if device is None:
            device = models.Device(employee_id=employee_id)
            self.db.add(device)
            self.db.flush()
        for k in ("public_key", "manufacturer", "model", "os_name", "os_version", "app_version"):
            if k in data and data[k] is not None:
                setattr(device, k, data[k])
        device.attestation_result = data.get("attestation_result") or "Skipped"
        active = self.db.scalar(
            select(models.Device).where(
                models.Device.employee_id == employee_id, models.Device.status == "Active"
            )
        )
        if active is None:
            device.status = "Active"
            emp.current_device_id = device.id
            action = "Register"
        else:
            device.status = "Pending"
            action = "ReplaceRequest"
            # notify admins later via category
        self.db.add(
            models.DeviceRegistration(employee_id=employee_id, device_id=device.id, action=action)
        )
        self._audit(actor, f"device.{action}", "Device", device.id, new={"status": device.status})
        self.db.commit()
        self.db.refresh(device)
        return device

    def approve_device(self, device_id: str, actor: str) -> models.Device:
        device = self.db.get(models.Device, device_id)
        if not device:
            raise NotFoundError("Device not found")
        # revoke previous active
        for d in self.db.scalars(
            select(models.Device).where(
                models.Device.employee_id == device.employee_id, models.Device.status == "Active"
            )
        ):
            d.status = "Replaced"
            d.revoked_at_utc = utcnow()
        device.status = "Active"
        emp = self._emp(device.employee_id)
        emp.current_device_id = device.id
        self.db.add(
            models.DeviceRegistration(
                employee_id=device.employee_id,
                device_id=device.id,
                action="Approve",
                reviewed_by=actor,
                reviewed_at_utc=utcnow(),
            )
        )
        self._audit(actor, "device.approve", "Device", device.id)
        self.db.commit()
        self.db.refresh(device)
        return device

    def reject_device(self, device_id: str, actor: str, notes: str = "") -> models.Device:
        device = self.db.get(models.Device, device_id)
        if not device:
            raise NotFoundError("Device not found")
        device.status = "Revoked"
        device.revoked_at_utc = utcnow()
        device.revoked_by = actor
        device.revoke_reason = notes or "Rejected"
        self.db.add(
            models.DeviceRegistration(
                employee_id=device.employee_id,
                device_id=device.id,
                action="Reject",
                reviewed_by=actor,
                reviewed_at_utc=utcnow(),
                notes=notes,
            )
        )
        self.db.commit()
        self.db.refresh(device)
        return device

    def revoke_device(self, device_id: str, actor: str, reason: str = "") -> models.Device:
        device = self.db.get(models.Device, device_id)
        if not device:
            raise NotFoundError("Device not found")
        device.status = "Revoked"
        device.revoked_at_utc = utcnow()
        device.revoked_by = actor
        device.revoke_reason = reason or "Revoked by admin"
        emp = self._emp(device.employee_id)
        if emp.current_device_id == device.id:
            emp.current_device_id = None
        self.db.add(
            models.DeviceRegistration(
                employee_id=device.employee_id,
                device_id=device.id,
                action="Revoke",
                reviewed_by=actor,
                reviewed_at_utc=utcnow(),
                notes=reason,
            )
        )
        self._audit(actor, "device.revoke", "Device", device.id, reason=reason)
        self.db.commit()
        self.db.refresh(device)
        return device

    def assert_device_allowed(self, employee_id: str, device_id: Optional[str], ip: Optional[str] = None) -> None:
        emp = self._emp(employee_id)
        if not device_id:
            self.db.add(
                models.DeviceSecurityEvent(
                    employee_id=employee_id,
                    event_type="MissingDeviceId",
                    severity="warning",
                    message="Attendance without device id",
                    ip_address=ip,
                )
            )
            self.db.commit()
            raise ForbiddenError("Device required", code="DEVICE_NOT_AUTHORIZED")
        device = self.db.get(models.Device, device_id)
        if not device or device.employee_id != employee_id or device.status != "Active":
            self.db.add(
                models.DeviceSecurityEvent(
                    employee_id=employee_id,
                    device_id=device_id,
                    event_type="UnauthorizedDevice",
                    severity="high",
                    message="Unauthorized device attendance attempt",
                    ip_address=ip,
                )
            )
            self.db.commit()
            raise ForbiddenError("Device not authorized", code="DEVICE_NOT_AUTHORIZED")
        device.last_active_at_utc = utcnow()
        emp.current_device_id = device.id

    # ----- shifts -----
    def create_shift(self, data: Dict[str, Any], actor: Optional[str] = None) -> models.Shift:
        if self.db.scalar(select(models.Shift).where(models.Shift.code == data["code"])):
            raise ConflictError("Shift code exists")
        shift = models.Shift(**{k: v for k, v in data.items() if hasattr(models.Shift, k)})
        self.db.add(shift)
        self.db.flush()
        self._audit(actor, "shift.create", "Shift", shift.id, new=data)
        self.db.commit()
        self.db.refresh(shift)
        return shift

    def update_shift(self, shift_id: str, data: Dict[str, Any], actor: Optional[str] = None) -> models.Shift:
        shift = self.db.get(models.Shift, shift_id)
        if not shift:
            raise NotFoundError("Shift not found")
        for k, v in data.items():
            if v is not None and hasattr(shift, k):
                setattr(shift, k, v)
        self._audit(actor, "shift.update", "Shift", shift.id, new=data)
        self.db.commit()
        self.db.refresh(shift)
        return shift

    def assign_shift(self, data: Dict[str, Any], actor: Optional[str] = None) -> List[models.ShiftAssignment]:
        shift = self.db.get(models.Shift, data["shift_id"])
        if not shift or shift.status != "Active":
            raise NotFoundError("Active shift not found")
        created: List[models.ShiftAssignment] = []
        employee_ids = data.get("employee_ids") or []
        if data.get("employee_id"):
            employee_ids = list(set(employee_ids + [data["employee_id"]]))
        targets = employee_ids or [None]
        for eid in targets:
            row = models.ShiftAssignment(
                shift_id=shift.id,
                employee_id=eid,
                department_id=data.get("department_id"),
                branch_id=data.get("branch_id"),
                effective_from=data["effective_from"],
                effective_to=data.get("effective_to"),
                priority=int(data.get("priority") or (10 if eid else 0)),
                created_by=actor,
            )
            self.db.add(row)
            created.append(row)
        self.db.flush()
        for row in created:
            self._audit(actor, "shift.assign", "ShiftAssignment", row.id)
        self.db.commit()
        return created

    def resolve_shift_for(self, employee: models.Employee, when: datetime) -> Optional[Tuple[models.Shift, date, datetime, datetime]]:
        local = when.astimezone(self._tz())
        work_date = local.date()
        # explicit schedule first
        sched = self.db.scalar(
            select(models.ShiftSchedule).where(
                models.ShiftSchedule.employee_id == employee.id,
                models.ShiftSchedule.work_date == work_date,
            )
        )
        if sched:
            shift = self.db.get(models.Shift, sched.shift_id)
            return (shift, work_date, sched.start_at_utc, sched.end_at_utc) if shift else None

        assigns = self.db.scalars(
            select(models.ShiftAssignment).where(
                models.ShiftAssignment.effective_from <= work_date,
                or_(models.ShiftAssignment.effective_to.is_(None), models.ShiftAssignment.effective_to >= work_date),
                or_(
                    models.ShiftAssignment.employee_id == employee.id,
                    and_(
                        models.ShiftAssignment.employee_id.is_(None),
                        models.ShiftAssignment.department_id == employee.department_id,
                    ),
                    and_(
                        models.ShiftAssignment.employee_id.is_(None),
                        models.ShiftAssignment.department_id.is_(None),
                        models.ShiftAssignment.branch_id == employee.branch_id,
                    ),
                ),
            )
        ).all()
        if not assigns:
            return None
        assigns = sorted(assigns, key=lambda a: a.priority, reverse=True)
        shift = self.db.get(models.Shift, assigns[0].shift_id)
        if not shift or shift.status != "Active":
            return None
        weekday = str(local.weekday())
        days = [d.strip() for d in (shift.applicable_days or "").split(",") if d.strip()]
        if days and weekday not in days:
            return None
        h, m, s = parse_hhmm(shift.start_time)
        start_local = datetime(work_date.year, work_date.month, work_date.day, h, m, s, tzinfo=self._tz())
        eh, em, es = parse_hhmm(shift.end_time)
        end_local = datetime(work_date.year, work_date.month, work_date.day, eh, em, es, tzinfo=self._tz())
        if shift.is_overnight or end_local <= start_local:
            end_local = end_local + timedelta(days=1)
        return shift, work_date, start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)

    def my_schedule(self, employee_id: str, from_date: date, to_date: date) -> List[Dict[str, Any]]:
        emp = self._emp(employee_id)
        out = []
        d = from_date
        while d <= to_date:
            noon = datetime(d.year, d.month, d.day, 12, 0, tzinfo=self._tz()).astimezone(timezone.utc)
            resolved = self.resolve_shift_for(emp, noon)
            if resolved:
                shift, work_date, start_at, end_at = resolved
                out.append(
                    {
                        "work_date": work_date.isoformat(),
                        "shift_id": shift.id,
                        "shift_code": shift.code,
                        "shift_name": shift.name,
                        "start_at_utc": start_at.isoformat(),
                        "end_at_utc": end_at.isoformat(),
                    }
                )
            d += timedelta(days=1)
        return out

    # ----- geofence -----
    def upsert_geofence(self, data: Dict[str, Any], geofence_id: Optional[str] = None) -> models.Geofence:
        if geofence_id:
            g = self.db.get(models.Geofence, geofence_id)
            if not g:
                raise NotFoundError("Geofence not found")
            for k, v in data.items():
                if v is not None and hasattr(g, k):
                    setattr(g, k, v)
        else:
            g = models.Geofence(**data)
            self.db.add(g)
        self.db.commit()
        self.db.refresh(g)
        return g

    def validate_geo(
        self,
        employee: models.Employee,
        lat: Optional[float],
        lon: Optional[float],
        accuracy: Optional[float],
        *,
        mock_suspected: bool = False,
    ):
        settings = self.db.scalar(select(models.SystemSettings).limit(1))
        enforced = bool(settings and settings.geofence_enforced)
        if not enforced:
            return "Skipped"
        if mock_suspected:
            raise ValidationAppError(
                "Mock location is not allowed",
                details={"code": "MOCK_LOCATION"},
            )
        if lat is None or lon is None:
            raise ValidationAppError("GPS location is required for attendance", details={"code": "GPS_REQUIRED"})
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
            raise ValidationAppError("Invalid GPS coordinates", details={"code": "GPS_INVALID"})
        if accuracy is not None and accuracy > 100:
            raise ValidationAppError("GPS accuracy too low", details={"code": "GPS_ACCURACY"})
        q = select(models.Geofence).where(models.Geofence.is_enabled.is_(True))
        if employee.branch_id:
            q = q.where(models.Geofence.branch_id == employee.branch_id)
        fences = list(self.db.scalars(q).all())
        if not fences:
            raise ValidationAppError(
                "No geofence configured for this branch",
                details={"code": "GEOFENCE_NOT_CONFIGURED"},
            )
        for f in fences:
            distance = haversine_m(lat, lon, f.latitude, f.longitude)
            if distance <= f.radius_meters:
                return "InsideGeofence"
        raise ValidationAppError(
            "Outside allowed attendance location",
            details={"code": "OUTSIDE_GEOFENCE"},
        )

    # ----- attendance -----
    def check_in(
        self,
        employee_id: str,
        device_id: Optional[str],
        lat: Optional[float],
        lon: Optional[float],
        accuracy: Optional[float],
        idempotency_key: Optional[str],
        actor: Optional[str],
        mock_suspected: bool = False,
        ip: Optional[str] = None,
    ) -> Dict[str, Any]:
        if idempotency_key:
            existing = self.db.scalar(
                select(models.AttendanceEvent).where(models.AttendanceEvent.idempotency_key == idempotency_key)
            )
            if existing:
                rec = self.db.get(models.AttendanceRecord, existing.attendance_record_id)
                return self._att_result(rec, existing)
        emp = self._emp(employee_id)
        if emp.status != EmployeeStatus.ACTIVE.value:
            raise ForbiddenError("Employee inactive", code="EMPLOYEE_INACTIVE")
        self.assert_device_allowed(employee_id, device_id, ip)
        now = utcnow()
        resolved = self.resolve_shift_for(emp, now)
        if not resolved:
            raise ValidationAppError("No shift assigned", details={"code": "SHIFT_NOT_FOUND"})
        shift, work_date, start_at, end_at = resolved
        # early window
        early = start_at - timedelta(minutes=shift.early_check_in_window_minutes or 0)
        if now < early:
            raise ValidationAppError("Too early to check in")
        if shift.late_check_in_limit_minutes is not None:
            limit = start_at + timedelta(minutes=shift.late_check_in_limit_minutes)
            if now > limit:
                raise ValidationAppError("Check-in window closed")
        loc = self.validate_geo(emp, lat, lon, accuracy, mock_suspected=mock_suspected)
        rec = self.db.scalar(
            select(models.AttendanceRecord).where(
                models.AttendanceRecord.employee_id == employee_id,
                models.AttendanceRecord.work_date == work_date,
                models.AttendanceRecord.shift_id == shift.id,
            )
        )
        if rec and rec.check_in_at_utc:
            raise ConflictError("Already checked in", code="DUPLICATE_CHECK_IN")
        if not rec:
            rec = models.AttendanceRecord(
                employee_id=employee_id, shift_id=shift.id, work_date=work_date, break_minutes=shift.break_duration_minutes
            )
            self.db.add(rec)
            self.db.flush()
        late = max(0, int((now - (start_at + timedelta(minutes=shift.grace_period_minutes or 0))).total_seconds() // 60))
        rec.check_in_at_utc = now
        rec.late_minutes = late
        rec.status = "Late" if late > 0 else "CheckedIn"
        rec.location_validation_status = loc
        ev = models.AttendanceEvent(
            attendance_record_id=rec.id,
            employee_id=employee_id,
            device_id=device_id,
            event_type="CheckIn",
            server_timestamp_utc=now,
            latitude=lat,
            longitude=lon,
            gps_accuracy_meters=accuracy,
            location_validation_status=loc,
            security_validation_result="Ok",
            idempotency_key=idempotency_key,
            actor_user_id=actor,
            new_value_json=json.dumps({"check_in_at_utc": now.isoformat(), "late_minutes": late}),
        )
        self.db.add(ev)
        if late > 0:
            self._notify(emp.user_id, "Late check-in", f"You are {late} minutes late", "attendance")
        self.db.commit()
        self.db.refresh(rec)
        self.db.refresh(ev)
        return self._att_result(rec, ev)

    def check_out(
        self,
        employee_id: str,
        device_id: Optional[str],
        lat: Optional[float],
        lon: Optional[float],
        accuracy: Optional[float],
        idempotency_key: Optional[str],
        actor: Optional[str],
        mock_suspected: bool = False,
        ip: Optional[str] = None,
    ) -> Dict[str, Any]:
        if idempotency_key:
            existing = self.db.scalar(
                select(models.AttendanceEvent).where(models.AttendanceEvent.idempotency_key == idempotency_key)
            )
            if existing:
                rec = self.db.get(models.AttendanceRecord, existing.attendance_record_id)
                return self._att_result(rec, existing)
        emp = self._emp(employee_id)
        self.assert_device_allowed(employee_id, device_id, ip)
        now = utcnow()
        resolved = self.resolve_shift_for(emp, now)
        if not resolved:
            # allow checkout against open record
            rec = self.db.scalar(
                select(models.AttendanceRecord)
                .where(
                    models.AttendanceRecord.employee_id == employee_id,
                    models.AttendanceRecord.check_in_at_utc.is_not(None),
                    models.AttendanceRecord.check_out_at_utc.is_(None),
                )
                .order_by(models.AttendanceRecord.check_in_at_utc.desc())
            )
            shift = self.db.get(models.Shift, rec.shift_id) if rec and rec.shift_id else None
            end_at = now
        else:
            shift, work_date, start_at, end_at = resolved
            rec = self.db.scalar(
                select(models.AttendanceRecord).where(
                    models.AttendanceRecord.employee_id == employee_id,
                    models.AttendanceRecord.work_date == work_date,
                    models.AttendanceRecord.shift_id == shift.id,
                )
            )
        if not rec or not rec.check_in_at_utc:
            raise ValidationAppError("No open check-in")
        if rec.check_out_at_utc:
            raise ConflictError("Already checked out", code="DUPLICATE_CHECK_OUT")
        loc = self.validate_geo(emp, lat, lon, accuracy, mock_suspected=mock_suspected)
        worked = int((now - rec.check_in_at_utc.replace(tzinfo=timezone.utc)).total_seconds() // 60)
        worked = max(0, worked - (rec.break_minutes or 0))
        early = 0
        ot = 0
        if shift:
            allowance = shift.early_departure_allowance_minutes or 0
            early = max(0, int((end_at - timedelta(minutes=allowance) - now).total_seconds() // 60))
            scheduled = int((end_at - (rec.check_in_at_utc.replace(tzinfo=timezone.utc))).total_seconds() // 60)
            ot = max(0, worked - max(scheduled - (rec.break_minutes or 0), 0))
        rec.check_out_at_utc = now
        rec.worked_minutes = worked
        rec.early_departure_minutes = early
        rec.overtime_minutes = ot
        rec.status = "CheckedOut"
        rec.location_validation_status = loc
        ev = models.AttendanceEvent(
            attendance_record_id=rec.id,
            employee_id=employee_id,
            device_id=device_id,
            event_type="CheckOut",
            server_timestamp_utc=now,
            latitude=lat,
            longitude=lon,
            gps_accuracy_meters=accuracy,
            location_validation_status=loc,
            security_validation_result="Ok",
            idempotency_key=idempotency_key,
            actor_user_id=actor,
            new_value_json=json.dumps(
                {"check_out_at_utc": now.isoformat(), "worked_minutes": worked, "early": early, "ot": ot}
            ),
        )
        self.db.add(ev)
        self.db.commit()
        self.db.refresh(rec)
        self.db.refresh(ev)
        return self._att_result(rec, ev)

    def _att_result(self, rec: models.AttendanceRecord, ev: models.AttendanceEvent) -> Dict[str, Any]:
        return {
            "attendance_record_id": rec.id,
            "event_id": ev.id,
            "server_timestamp_utc": ev.server_timestamp_utc.isoformat(),
            "status": rec.status,
            "late_minutes": rec.late_minutes,
            "early_departure_minutes": rec.early_departure_minutes,
            "worked_minutes": rec.worked_minutes,
            "overtime_minutes": rec.overtime_minutes,
            "shift_id": rec.shift_id,
            "work_date": rec.work_date.isoformat(),
            "location_validation_status": rec.location_validation_status,
            "check_in_at_utc": rec.check_in_at_utc.isoformat() if rec.check_in_at_utc else None,
            "check_out_at_utc": rec.check_out_at_utc.isoformat() if rec.check_out_at_utc else None,
        }

    def dashboard(self, employee_id: str) -> Dict[str, Any]:
        emp = self._emp(employee_id)
        now = utcnow()
        resolved = self.resolve_shift_for(emp, now)
        today = now.astimezone(self._tz()).date()
        rec = None
        shift_info = None
        if resolved:
            shift, work_date, start_at, end_at = resolved
            today = work_date
            shift_info = {
                "shift_id": shift.id,
                "name": shift.name,
                "code": shift.code,
                "start_at_utc": start_at.isoformat(),
                "end_at_utc": end_at.isoformat(),
            }
            rec = self.db.scalar(
                select(models.AttendanceRecord).where(
                    models.AttendanceRecord.employee_id == employee_id,
                    models.AttendanceRecord.work_date == work_date,
                    models.AttendanceRecord.shift_id == shift.id,
                )
            )
        attendance = {
            "status": "NotCheckedIn",
            "late_minutes": 0,
            "worked_minutes": 0,
            "check_in_at_utc": None,
            "check_out_at_utc": None,
        }
        if rec:
            attendance = {
                "attendance_record_id": rec.id,
                "status": rec.status,
                "late_minutes": rec.late_minutes,
                "worked_minutes": rec.worked_minutes,
                "check_in_at_utc": rec.check_in_at_utc.isoformat() if rec.check_in_at_utc else None,
                "check_out_at_utc": rec.check_out_at_utc.isoformat() if rec.check_out_at_utc else None,
            }
        return {
            "employee": {
                "id": emp.id,
                "full_name": emp.full_name,
                "employee_code": emp.employee_code,
                "profile_image_url": emp.profile_image_url,
            },
            "work_date": today.isoformat(),
            "shift": shift_info,
            "attendance": attendance,
        }

    # ----- corrections -----
    def create_correction(self, employee_id: str, data: Dict[str, Any]) -> models.AttendanceCorrectionRequest:
        row = models.AttendanceCorrectionRequest(employee_id=employee_id, **data)
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def decide_correction(self, request_id: str, approve: bool, actor: str, notes: str = "") -> models.AttendanceCorrectionRequest:
        req = self.db.get(models.AttendanceCorrectionRequest, request_id)
        if not req or req.status != "Pending":
            raise ValidationAppError("Request not pending")
        req.status = "Approved" if approve else "Rejected"
        req.reviewer_user_id = actor
        req.reviewed_at_utc = utcnow()
        req.review_notes = notes
        if approve:
            rec = None
            if req.attendance_record_id:
                rec = self.db.get(models.AttendanceRecord, req.attendance_record_id)
            if rec is None:
                rec = models.AttendanceRecord(
                    employee_id=req.employee_id,
                    work_date=req.attendance_date,
                    status="CheckedOut" if req.requested_check_out_at_utc else "CheckedIn",
                    is_manual=True,
                )
                self.db.add(rec)
                self.db.flush()
            original = {
                "check_in_at_utc": rec.check_in_at_utc.isoformat() if rec.check_in_at_utc else None,
                "check_out_at_utc": rec.check_out_at_utc.isoformat() if rec.check_out_at_utc else None,
            }
            if req.requested_check_in_at_utc:
                rec.check_in_at_utc = req.requested_check_in_at_utc
            if req.requested_check_out_at_utc:
                rec.check_out_at_utc = req.requested_check_out_at_utc
            rec.status = "CheckedOut" if rec.check_out_at_utc else "CheckedIn"
            new = {
                "check_in_at_utc": rec.check_in_at_utc.isoformat() if rec.check_in_at_utc else None,
                "check_out_at_utc": rec.check_out_at_utc.isoformat() if rec.check_out_at_utc else None,
            }
            self.db.add(
                models.AttendanceEvent(
                    attendance_record_id=rec.id,
                    employee_id=req.employee_id,
                    event_type="Approval",
                    server_timestamp_utc=utcnow(),
                    actor_user_id=actor,
                    original_value_json=json.dumps(original),
                    new_value_json=json.dumps(new),
                    reason=notes or req.reason_code,
                )
            )
            self._audit(actor, "attendance.correction.approve", "AttendanceRecord", rec.id, original, new, notes)
            emp = self._emp(req.employee_id)
            self._notify(emp.user_id, "Correction approved", "Your attendance correction was approved", "corrections")
        else:
            emp = self._emp(req.employee_id)
            self._notify(emp.user_id, "Correction rejected", notes or "Rejected", "corrections")
        self.db.commit()
        self.db.refresh(req)
        return req

    def adjust_attendance(self, record_id: str, data: Dict[str, Any], actor: str) -> models.AttendanceRecord:
        rec = self.db.get(models.AttendanceRecord, record_id)
        if not rec:
            raise NotFoundError("Attendance not found")
        original = {
            "check_in_at_utc": rec.check_in_at_utc.isoformat() if rec.check_in_at_utc else None,
            "check_out_at_utc": rec.check_out_at_utc.isoformat() if rec.check_out_at_utc else None,
            "status": rec.status,
        }
        for k in ("check_in_at_utc", "check_out_at_utc", "status", "notes"):
            if k in data and data[k] is not None:
                setattr(rec, k, data[k])
        rec.is_manual = True
        new = {
            "check_in_at_utc": rec.check_in_at_utc.isoformat() if rec.check_in_at_utc else None,
            "check_out_at_utc": rec.check_out_at_utc.isoformat() if rec.check_out_at_utc else None,
            "status": rec.status,
        }
        self.db.add(
            models.AttendanceEvent(
                attendance_record_id=rec.id,
                employee_id=rec.employee_id,
                event_type="AdminAdjustment",
                server_timestamp_utc=utcnow(),
                actor_user_id=actor,
                original_value_json=json.dumps(original),
                new_value_json=json.dumps(new),
                reason=data.get("reason"),
            )
        )
        self._audit(actor, "attendance.adjust", "AttendanceRecord", rec.id, original, new, data.get("reason"))
        self.db.commit()
        self.db.refresh(rec)
        return rec

    # ----- reports / dashboard -----
    def overview(self) -> Dict[str, Any]:
        today = utcnow().astimezone(self._tz()).date()
        total = self.db.scalar(select(func.count(models.Employee.id))) or 0
        working = self.db.scalar(
            select(func.count(models.AttendanceRecord.id)).where(
                models.AttendanceRecord.work_date == today,
                models.AttendanceRecord.check_in_at_utc.is_not(None),
                models.AttendanceRecord.check_out_at_utc.is_(None),
            )
        ) or 0
        late = self.db.scalar(
            select(func.count(models.AttendanceRecord.id)).where(
                models.AttendanceRecord.work_date == today, models.AttendanceRecord.late_minutes > 0
            )
        ) or 0
        pending_devices = self.db.scalar(
            select(func.count(models.Device.id)).where(models.Device.status == "Pending")
        ) or 0
        unauthorized = self.db.scalar(
            select(func.count(models.DeviceSecurityEvent.id)).where(
                models.DeviceSecurityEvent.event_type == "UnauthorizedDevice"
            )
        ) or 0
        return {
            "total_employees": total,
            "currently_working": working,
            "late_today": late,
            "pending_devices": pending_devices,
            "unauthorized_device_attempts": unauthorized,
            "absent_today": 0,
            "on_leave_today": 0,
            "not_checked_out": working,
        }

    def report_rows(
        self, kind: str, date_from: date, date_to: date, branch_id: Optional[str] = None, department_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        q = select(models.AttendanceRecord).where(
            models.AttendanceRecord.work_date >= date_from, models.AttendanceRecord.work_date <= date_to
        )
        rows = self.db.scalars(q).all()
        out = []
        for r in rows:
            emp = self.db.get(models.Employee, r.employee_id)
            if not emp:
                continue
            if branch_id and emp.branch_id != branch_id:
                continue
            if department_id and emp.department_id != department_id:
                continue
            item = {
                "employee_id": emp.id,
                "employee_code": emp.employee_code,
                "full_name": emp.full_name,
                "work_date": r.work_date.isoformat(),
                "status": r.status,
                "check_in_at_utc": r.check_in_at_utc.isoformat() if r.check_in_at_utc else None,
                "check_out_at_utc": r.check_out_at_utc.isoformat() if r.check_out_at_utc else None,
                "late_minutes": r.late_minutes,
                "early_departure_minutes": r.early_departure_minutes,
                "worked_minutes": r.worked_minutes,
                "overtime_minutes": r.overtime_minutes,
            }
            if kind == "late-arrivals" and r.late_minutes <= 0:
                continue
            if kind == "early-departures" and r.early_departure_minutes <= 0:
                continue
            if kind == "absences" and r.status != "Absent":
                continue
            if kind == "overtime" and r.overtime_minutes <= 0:
                continue
            out.append(item)
        return out

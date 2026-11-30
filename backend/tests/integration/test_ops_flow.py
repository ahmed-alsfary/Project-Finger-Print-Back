from datetime import date, timedelta

from fastapi.testclient import TestClient


def test_shift_device_attendance_flow(client: TestClient, admin_token: str):
    h = {"Authorization": f"Bearer {admin_token}"}

    shift = client.post(
        "/api/v1/shifts",
        headers=h,
        json={
            "name": "Morning",
            "code": "M1",
            "start_time": "00:00:00",
            "end_time": "23:59:00",
            "grace_period_minutes": 10,
            "early_check_in_window_minutes": 1440,
            "is_overnight": False,
            "applicable_days": "0,1,2,3,4,5,6",
        },
    )
    assert shift.status_code == 200, shift.text
    shift_id = shift.json()["id"]

    emp = client.post(
        "/api/v1/employees",
        headers=h,
        json={
            "full_name": "Ops User",
            "phone_number": "+9647700000099",
            "employee_code": "OPS99",
            "hire_date": date.today().isoformat(),
        },
    )
    assert emp.status_code == 201, emp.text
    employee_id = emp.json()["id"]

    assigned = client.post(
        "/api/v1/shifts/assign",
        headers=h,
        json={
            "shift_id": shift_id,
            "employee_ids": [employee_id],
            "effective_from": (date.today() - timedelta(days=1)).isoformat(),
            "priority": 20,
        },
    )
    assert assigned.status_code == 200, assigned.text

    # login employee via OTP override
    login = client.post("/api/v1/auth/login", json={"phone_number": "+9647700000099"})
    assert login.status_code == 200
    challenge_id = login.json()["challenge_id"]
    from app.infrastructure.database.session import SessionLocal
    from app.infrastructure.database import models
    from app.infrastructure.otp.service import hash_otp

    db = SessionLocal()
    try:
        ch = db.get(models.OtpChallenge, challenge_id)
        ch.code_hash = hash_otp("111222")
        db.commit()
    finally:
        db.close()
    tok = client.post("/api/v1/auth/verify-otp", json={"challenge_id": challenge_id, "otp": "111222"})
    assert tok.status_code == 200, tok.text
    eh = {"Authorization": f"Bearer {tok.json()['access_token']}"}

    reg = client.post(
        "/api/v1/auth/register-device",
        headers=eh,
        json={"model": "Test", "os_name": "Android", "app_version": "1"},
    )
    assert reg.status_code == 200, reg.text
    device_id = reg.json()["id"]
    assert reg.json()["status"] == "Active"

    punch_headers = {**eh, "X-Device-Id": device_id, "Idempotency-Key": "in-1"}
    cin = client.post("/api/v1/attendance/check-in", headers=punch_headers, json={})
    assert cin.status_code == 200, cin.text
    assert cin.json()["status"] in ("CheckedIn", "Late")

    # idempotent replay
    cin2 = client.post("/api/v1/attendance/check-in", headers=punch_headers, json={})
    assert cin2.status_code == 200
    assert cin2.json()["event_id"] == cin.json()["event_id"]

    cout = client.post(
        "/api/v1/attendance/check-out",
        headers={**eh, "X-Device-Id": device_id, "Idempotency-Key": "out-1"},
        json={},
    )
    assert cout.status_code == 200, cout.text
    assert cout.json()["status"] == "CheckedOut"

    overview = client.get("/api/v1/dashboard/overview", headers=h)
    assert overview.status_code == 200
    assert "total_employees" in overview.json()

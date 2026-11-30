from datetime import date

from fastapi.testclient import TestClient


def test_health(client: TestClient):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_admin_login_and_refresh(client: TestClient):
    login = client.post(
        "/api/v1/auth/admin/login",
        json={"email_or_phone": "admin@attendance.local", "password": "ChangeMeAdmin123!"},
    )
    assert login.status_code == 200, login.text
    body = login.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert "SuperAdmin" in body["user"]["roles"]
    assert "employees.read" in body["user"]["permissions"]

    refreshed = client.post(
        "/api/v1/auth/refresh-token",
        json={"refresh_token": body["refresh_token"]},
    )
    assert refreshed.status_code == 200, refreshed.text
    assert refreshed.json()["access_token"]


def test_employee_crud_flow(client: TestClient, admin_token: str):
    headers = {"Authorization": f"Bearer {admin_token}"}

    create = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "full_name": "Ahmed Ali",
            "phone_number": "+9647700000010",
            "employee_code": "E010",
            "hire_date": date.today().isoformat(),
            "notes": "Phase 2 test",
        },
    )
    assert create.status_code == 201, create.text
    employee = create.json()
    assert employee["employee_code"] == "E010"
    assert employee["status"] == "Active"
    employee_id = employee["id"]

    listed = client.get("/api/v1/employees?search=Ahmed", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total_count"] >= 1

    detail = client.get(f"/api/v1/employees/{employee_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["full_name"] == "Ahmed Ali"

    updated = client.put(
        f"/api/v1/employees/{employee_id}",
        headers=headers,
        json={"full_name": "Ahmed Ali Updated"},
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Ahmed Ali Updated"

    suspended = client.post(f"/api/v1/employees/{employee_id}/suspend", headers=headers)
    assert suspended.status_code == 200
    assert suspended.json()["status"] == "Suspended"

    activated = client.post(f"/api/v1/employees/{employee_id}/activate", headers=headers)
    assert activated.status_code == 200
    assert activated.json()["status"] == "Active"


def test_otp_login_for_employee(client: TestClient, admin_token: str, caplog):
    headers = {"Authorization": f"Bearer {admin_token}"}
    create = client.post(
        "/api/v1/employees",
        headers=headers,
        json={
            "full_name": "Sara Omar",
            "phone_number": "+9647700000020",
            "employee_code": "E020",
            "hire_date": date.today().isoformat(),
        },
    )
    assert create.status_code == 201, create.text

    login = client.post("/api/v1/auth/login", json={"phone_number": "+9647700000020"})
    assert login.status_code == 200, login.text
    challenge_id = login.json()["challenge_id"]

    # LoggingSmsSender writes OTP into logs; for tests, read last challenge from DB via wrong OTP then
    # use a direct DB approach: regenerate by reading OtpChallenge is hashed — instead mock by
    # verifying invalid OTP path, then use admin path only.
    bad = client.post(
        "/api/v1/auth/verify-otp",
        json={"challenge_id": challenge_id, "otp": "000000"},
    )
    assert bad.status_code == 401

    # Extract OTP from log messages emitted by LoggingSmsSender
    otp = None
    for record in caplog.records:
        if "OTP SMS" in record.getMessage() and "+9647700000020" in record.getMessage():
            otp = record.getMessage().rsplit(" ", 1)[-1]
            break

    if otp is None:
        # Fallback: query DB through app engine
        from app.infrastructure.database.session import SessionLocal
        from app.infrastructure.database import models
        from app.infrastructure.otp.service import verify_otp
        from sqlalchemy import select

        db = SessionLocal()
        try:
            challenge = db.get(models.OtpChallenge, challenge_id)
            # Brute force is not ideal; recreate known OTP by replacing hash
            from app.infrastructure.otp.service import hash_otp

            otp = "654321"
            challenge.code_hash = hash_otp(otp)
            db.commit()
        finally:
            db.close()

    ok = client.post(
        "/api/v1/auth/verify-otp",
        json={"challenge_id": challenge_id, "otp": otp},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["employee"]["employee_code"] == "E020"

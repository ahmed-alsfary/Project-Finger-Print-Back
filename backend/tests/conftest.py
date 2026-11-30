import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_DB = Path(__file__).resolve().parent / "test_attendance.db"

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-unit-tests"
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "ChangeMeAdmin123!"
os.environ["BOOTSTRAP_ADMIN_PHONE"] = "+9647000000001"
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = "admin@attendance.local"

from app.config import get_settings

get_settings.cache_clear()


@pytest.fixture(scope="session")
def client():
    if TEST_DB.exists():
        TEST_DB.unlink()

    # Import after settings env is set and cache cleared
    import app.infrastructure.database.session as session_module
    from app.config import get_settings as gs
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    gs.cache_clear()
    settings = gs()
    session_module.engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
        pool_pre_ping=True,
    )
    session_module.SessionLocal = sessionmaker(
        bind=session_module.engine, autocommit=False, autoflush=False
    )

    from app.main import create_app

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client

    if TEST_DB.exists():
        TEST_DB.unlink()


@pytest.fixture()
def admin_token(client: TestClient) -> str:
    response = client.post(
        "/api/v1/auth/admin/login",
        json={
            "email_or_phone": "admin@attendance.local",
            "password": "ChangeMeAdmin123!",
        },
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]

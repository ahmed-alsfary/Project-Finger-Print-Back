from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Smart Attendance API"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    debug: bool = True

    # Use SQLite for local/dev when Postgres is unavailable; override via DATABASE_URL
    database_url: str = "sqlite:///./attendance.db"

    jwt_secret_key: str = "change-me-in-production-use-long-random-string"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 30

    otp_expire_seconds: int = 300
    otp_length: int = 6
    max_otp_attempts: int = 5
    max_failed_logins: int = 5
    lockout_minutes: int = 15

    # Bootstrap Super Admin (seeded on startup if missing)
    bootstrap_admin_phone: str = "+9647000000001"
    bootstrap_admin_email: str = "admin@attendance.local"
    bootstrap_admin_password: str = "ChangeMeAdmin123!"
    bootstrap_admin_name: str = "System Admin"

    organization_name: str = "Default Organization"
    timezone_id: str = "Asia/Baghdad"
    default_language: str = "ar"

    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

import logging
import secrets
from abc import ABC, abstractmethod

from app.config import get_settings
from app.infrastructure.security.passwords import hash_password, verify_password

logger = logging.getLogger(__name__)


class SmsSender(ABC):
    @abstractmethod
    def send(self, phone_number: str, message: str) -> None:
        raise NotImplementedError


class LoggingSmsSender(SmsSender):
    """Development SMS adapter — logs OTP instead of sending."""

    def send(self, phone_number: str, message: str) -> None:
        logger.info("OTP SMS to %s: %s", phone_number, message)


def generate_otp_code() -> str:
    settings = get_settings()
    upper = 10**settings.otp_length
    return str(secrets.randbelow(upper)).zfill(settings.otp_length)


def hash_otp(code: str) -> str:
    return hash_password(code)


def verify_otp(code: str, code_hash: str) -> bool:
    return verify_password(code, code_hash)

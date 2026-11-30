import hashlib

from passlib.context import CryptContext

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return _pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return _pwd_context.verify(plain_password, password_hash)


def hash_refresh_token(token: str) -> str:
    """SHA-256 for opaque refresh tokens (supports indexed lookup)."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

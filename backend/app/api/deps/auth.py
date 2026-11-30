from dataclasses import dataclass
from typing import List, Optional

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.infrastructure.database.session import get_db
from app.infrastructure.security.jwt_tokens import decode_access_token
from app.shared.errors import ForbiddenError, UnauthorizedError

_bearer = HTTPBearer(auto_error=False)


@dataclass
class CurrentUser:
    id: str
    employee_id: Optional[str]
    roles: List[str]
    permissions: List[str]


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> CurrentUser:
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError("Missing bearer token")
    try:
        payload = decode_access_token(credentials.credentials)
    except ValueError as exc:
        raise UnauthorizedError(str(exc)) from exc
    return CurrentUser(
        id=payload["sub"],
        employee_id=payload.get("employee_id"),
        roles=list(payload.get("roles") or []),
        permissions=list(payload.get("permissions") or []),
    )


def require_permissions(*required: str):
    def _dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        missing = [p for p in required if p not in user.permissions]
        if missing:
            raise ForbiddenError(f"Missing permissions: {', '.join(missing)}")
        return user

    return _dependency


def get_db_session(db: Session = Depends(get_db)) -> Session:
    return db

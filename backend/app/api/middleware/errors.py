from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.shared.errors import AppError

logger = logging.getLogger(__name__)


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        correlation_id = request.headers.get("X-Correlation-Id") or str(uuid.uuid4())
        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers["X-Correlation-Id"] = correlation_id
        return response


def _problem(
    *,
    status: int,
    code: str,
    title: str,
    detail: Any = None,
    correlation_id: Optional[str] = None,
) -> Dict[str, Any]:
    body: Dict[str, Any] = {
        "type": f"https://api.attendance.local/errors/{code.lower().replace('_', '-')}",
        "title": title,
        "status": status,
        "code": code,
    }
    if detail is not None:
        body["detail"] = detail
    if correlation_id:
        body["traceId"] = correlation_id
    return body


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError):
        correlation_id = getattr(request.state, "correlation_id", None)
        return JSONResponse(
            status_code=exc.status_code,
            content=_problem(
                status=exc.status_code,
                code=exc.code,
                title=exc.message,
                detail=exc.details,
                correlation_id=correlation_id,
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        correlation_id = getattr(request.state, "correlation_id", None)
        return JSONResponse(
            status_code=400,
            content=_problem(
                status=400,
                code="VALIDATION_ERROR",
                title="Validation error",
                detail=exc.errors(),
                correlation_id=correlation_id,
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_handler(request: Request, exc: Exception):
        correlation_id = getattr(request.state, "correlation_id", None)
        logger.exception("Unhandled error correlation_id=%s", correlation_id)
        return JSONResponse(
            status_code=500,
            content=_problem(
                status=500,
                code="INTERNAL_ERROR",
                title="Internal server error",
                correlation_id=correlation_id,
            ),
        )

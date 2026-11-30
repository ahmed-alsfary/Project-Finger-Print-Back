from fastapi import APIRouter

from app.api.v1 import auth, employees, health, ops, organization

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(employees.router, prefix="/employees", tags=["Employees"])
api_router.include_router(organization.router, tags=["Organization"])
api_router.include_router(ops.router, tags=["Ops"])

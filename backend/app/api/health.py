"""Health and readiness endpoints.

- GET /health       : Liveness check (always fast, never wakes DB/storage).
- GET /health/ready : Readiness check (verifies PostgreSQL connectivity).
"""

from __future__ import annotations

from fastapi import APIRouter, Response, status

from app.core.config import get_settings
from app.core.db import check_database_connection

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
    }


@router.get("/health/ready")
def health_ready(response: Response) -> dict[str, object]:
    settings = get_settings()
    db_ok, db_status = check_database_connection()
    overall = "ok" if db_ok else "degraded"
    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {
        "status": overall,
        "checks": {
            "database": db_status,
            "object_storage_configured": settings.storage_configured,
        },
    }

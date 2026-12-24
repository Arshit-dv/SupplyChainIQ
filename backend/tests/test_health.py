"""Tests for FastAPI health and readiness endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.api import health as health_module
from app.main import app

client = TestClient(app)


def test_health_returns_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "SupplyChainIQ API"
    assert "version" in body


def test_health_ready_returns_503_when_db_unavailable(monkeypatch) -> None:
    monkeypatch.setattr(health_module, "check_database_connection", lambda: (False, "not_configured"))
    response = client.get("/health/ready")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"]["database"] == "not_configured"


def test_health_ready_returns_200_when_db_ok(monkeypatch) -> None:
    monkeypatch.setattr(health_module, "check_database_connection", lambda: (True, "ok"))
    response = client.get("/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"]["database"] == "ok"

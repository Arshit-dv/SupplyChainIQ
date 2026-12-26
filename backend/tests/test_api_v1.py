"""Unit tests for SupplyChainIQ API v1 routes using mocked service responses."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.api import v1 as v1_module
from app.core.db import get_db
from app.main import app


def _dummy_db():
    yield None


app.dependency_overrides[get_db] = _dummy_db
client = TestClient(app)


def test_filters_endpoint(monkeypatch) -> None:
    monkeypatch.setattr(
        v1_module.dataco_service,
        "get_filter_options",
        lambda _db: {
            "markets": ["Europe", "LATAM"],
            "shipping_modes": ["Standard Class"],
            "departments": ["Apparel"],
            "delivery_statuses": ["Late delivery"],
            "years": [2015, 2016, 2017],
        },
    )
    resp = client.get("/api/v1/filters")
    assert resp.status_code == 200
    assert resp.json()["markets"] == ["Europe", "LATAM"]


def test_overview_endpoint_passes_filters(monkeypatch) -> None:
    captured = {}

    def fake_overview(_db, f):
        captured["market"] = f.market
        captured["year"] = f.year
        return {
            "kpis": {
                "total_order_items": 100,
                "total_orders": 40,
                "total_sales": 5000.0,
                "net_revenue": 4500.0,
                "total_profit": 900.0,
                "avg_order_item_value": 45.0,
                "profit_margin_pct": 20.0,
                "late_delivery_rate_pct": 52.5,
                "avg_shipping_days_real": 3.5,
                "avg_shipping_days_scheduled": 2.9,
                "negative_profit_items": 8,
            },
            "by_market": [],
            "by_shipping_mode": [],
        }

    monkeypatch.setattr(v1_module.dataco_service, "get_overview", fake_overview)
    resp = client.get("/api/v1/overview?market=LATAM&year=2017")
    assert resp.status_code == 200
    assert captured == {"market": "LATAM", "year": 2017}
    assert resp.json()["kpis"]["total_orders"] == 40


def test_orders_pagination_validation() -> None:
    resp = client.get("/api/v1/orders?page=0&page_size=200")
    assert resp.status_code == 422


def test_orders_endpoint_returns_paginated_payload(monkeypatch) -> None:
    monkeypatch.setattr(
        v1_module.dataco_service,
        "get_orders_page",
        lambda _db, _f, page, page_size, sort: {
            "items": [],
            "page": page,
            "page_size": page_size,
            "total": 0,
            "total_pages": 0,
        },
    )
    resp = client.get("/api/v1/orders?page=2&page_size=20&sort=sales_desc")
    assert resp.status_code == 200
    assert resp.json()["page"] == 2
    assert resp.json()["page_size"] == 20


def test_provenance_endpoint(monkeypatch) -> None:
    monkeypatch.setattr(
        v1_module.dataco_service,
        "get_provenance",
        lambda _db: {
            "sources": [],
            "etl_runs": [],
            "warehouse_row_counts": {"dataco.fact_order_items": 180519},
        },
    )
    resp = client.get("/api/v1/provenance")
    assert resp.status_code == 200
    assert resp.json()["warehouse_row_counts"]["dataco.fact_order_items"] == 180519


def test_analytics_phase4_endpoint(monkeypatch) -> None:
    monkeypatch.setattr(
        v1_module.phase4_service,
        "get_phase4_results",
        lambda: {"dataset_id": "dataco_smart_supply_chain", "rows_analyzed": 180519},
    )
    resp = client.get("/api/v1/analytics/phase4")
    assert resp.status_code == 200
    assert resp.json()["rows_analyzed"] == 180519

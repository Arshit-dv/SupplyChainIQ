"""API v1 routes for DataCo analytics, evidence explorer, and provenance."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.analytics import phase4_service
from app.core.db import get_db
from app.schemas.analytics import (
    FilterOptions,
    LogisticsResponse,
    OverviewResponse,
    PaginatedOrdersResponse,
    ProductsResponse,
    ProvenanceResponse,
    TrendPoint,
)
from app.services import dataco_service

router = APIRouter(prefix="/api/v1", tags=["analytics"])


def _make_filters(
    market: str | None = Query(None),
    shipping_mode: str | None = Query(None),
    department: str | None = Query(None),
    delivery_status: str | None = Query(None),
    year: int | None = Query(None, ge=2000, le=2100),
    search: str | None = Query(None, max_length=100),
) -> dataco_service.DataCoFilters:
    return dataco_service.DataCoFilters(
        market=market or None,
        shipping_mode=shipping_mode or None,
        department=department or None,
        delivery_status=delivery_status or None,
        year=year,
        search=search or None,
    )


@router.get("/filters", response_model=FilterOptions)
def filters(db: Session = Depends(get_db)) -> dict:
    return dataco_service.get_filter_options(db)


@router.get("/overview", response_model=OverviewResponse)
def overview(
    f: dataco_service.DataCoFilters = Depends(_make_filters),
    db: Session = Depends(get_db),
) -> dict:
    return dataco_service.get_overview(db, f)


@router.get("/trends", response_model=list[TrendPoint])
def trends(
    f: dataco_service.DataCoFilters = Depends(_make_filters),
    db: Session = Depends(get_db),
) -> list[dict]:
    return dataco_service.get_trends(db, f)


@router.get("/logistics", response_model=LogisticsResponse)
def logistics(
    f: dataco_service.DataCoFilters = Depends(_make_filters),
    db: Session = Depends(get_db),
) -> dict:
    return dataco_service.get_logistics(db, f)


@router.get("/products", response_model=ProductsResponse)
def products(
    limit: int = Query(20, ge=1, le=100),
    f: dataco_service.DataCoFilters = Depends(_make_filters),
    db: Session = Depends(get_db),
) -> dict:
    return dataco_service.get_products(db, f, limit=limit)


@router.get("/orders", response_model=PaginatedOrdersResponse)
def orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    sort: str = Query("order_ts_desc"),
    f: dataco_service.DataCoFilters = Depends(_make_filters),
    db: Session = Depends(get_db),
) -> dict:
    return dataco_service.get_orders_page(db, f, page=page, page_size=page_size, sort=sort)


@router.get("/provenance", response_model=ProvenanceResponse)
def provenance(db: Session = Depends(get_db)) -> dict:
    return dataco_service.get_provenance(db)


@router.get("/analytics/phase4")
def analytics_phase4() -> dict:
    """Return precomputed Phase 4 data mining results (Methods B, C, D, E)."""
    try:
        return phase4_service.get_phase4_results()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

"""Typed response models for DataCo analytics, explorer, and provenance APIs."""

from __future__ import annotations

from datetime import date, datetime
from pydantic import BaseModel, Field


class FilterOptions(BaseModel):
    markets: list[str]
    shipping_modes: list[str]
    departments: list[str]
    delivery_statuses: list[str]
    years: list[int]


class OverviewKPIs(BaseModel):
    total_order_items: int
    total_orders: int
    total_sales: float
    net_revenue: float
    total_profit: float
    avg_order_item_value: float
    profit_margin_pct: float
    late_delivery_rate_pct: float
    avg_shipping_days_real: float
    avg_shipping_days_scheduled: float
    negative_profit_items: int


class TrendPoint(BaseModel):
    period: str  # YYYY-MM
    sales: float
    profit: float
    order_items: int
    orders: int
    late_delivery_rate_pct: float


class BreakdownItem(BaseModel):
    label: str
    sales: float
    profit: float
    order_items: int
    late_delivery_rate_pct: float | None = None
    avg_days_real: float | None = None
    avg_days_scheduled: float | None = None


class OverviewResponse(BaseModel):
    kpis: OverviewKPIs
    by_market: list[BreakdownItem]
    by_shipping_mode: list[BreakdownItem]


class LogisticsResponse(BaseModel):
    by_delivery_status: list[BreakdownItem]
    by_shipping_mode: list[BreakdownItem]
    by_region: list[BreakdownItem]
    shipping_delay_histogram: list[dict[str, int | str]]


class ProductItem(BaseModel):
    product_card_id: int
    product_name: str
    category_id: int
    category_name: str
    department_name: str
    product_price: float
    units_sold: int
    sales: float
    profit: float
    profit_margin_pct: float


class ProductsResponse(BaseModel):
    by_department: list[BreakdownItem]
    top_products: list[ProductItem]


class OrderItemRecord(BaseModel):
    order_item_id: int
    order_id: int
    order_ts: datetime
    shipping_ts: datetime | None
    product_name: str
    category_name: str
    department_name: str
    market: str
    order_region: str
    order_country: str
    order_city: str
    customer_segment: str
    payment_type: str
    shipping_mode: str
    order_status: str
    delivery_status: str
    late_delivery_risk: bool
    days_shipping_real: int
    days_shipment_scheduled: int
    item_quantity: int
    item_product_price: float
    sales: float
    item_discount: float
    item_total: float
    order_profit: float


class PaginatedOrdersResponse(BaseModel):
    items: list[OrderItemRecord]
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    total: int = Field(ge=0)
    total_pages: int = Field(ge=0)


class SourceRegistryEntry(BaseModel):
    source_id: str
    display_name: str
    source_url: str
    licence: str
    version_label: str | None
    retrieval_date: date | None
    file_name: str | None
    file_size_bytes: int | None
    sha256_checksum: str | None
    encoding: str | None
    grain_note: str
    known_limits: str | None
    approved: bool


class EtlRunEntry(BaseModel):
    run_id: int
    source_id: str
    pipeline_name: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    rows_read: int
    rows_loaded: int
    rows_rejected: int
    raw_object_key: str | None
    error_message: str | None


class ProvenanceResponse(BaseModel):
    sources: list[SourceRegistryEntry]
    etl_runs: list[EtlRunEntry]
    warehouse_row_counts: dict[str, int]

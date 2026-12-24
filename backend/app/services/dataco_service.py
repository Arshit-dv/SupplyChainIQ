"""Parameterized analytical SQL queries for the isolated `dataco` star schema.

All user-provided filters are bound strictly as SQLAlchemy parameters (never
string-interpolated into SQL).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass(frozen=True)
class DataCoFilters:
    market: str | None = None
    shipping_mode: str | None = None
    department: str | None = None
    delivery_status: str | None = None
    year: int | None = None
    search: str | None = None


def _build_where(filters: DataCoFilters, include_search: bool = False) -> tuple[str, dict[str, Any]]:
    clauses: list[str] = []
    params: dict[str, Any] = {}

    if filters.market:
        clauses.append("g.market = :market")
        params["market"] = filters.market
    if filters.shipping_mode:
        clauses.append("f.shipping_mode = :shipping_mode")
        params["shipping_mode"] = filters.shipping_mode
    if filters.department:
        clauses.append("p.department_name = :department")
        params["department"] = filters.department
    if filters.delivery_status:
        clauses.append("f.delivery_status = :delivery_status")
        params["delivery_status"] = filters.delivery_status
    if filters.year is not None:
        clauses.append("d.year = :year")
        params["year"] = filters.year
    if include_search and filters.search:
        clauses.append(
            "(p.product_name ILIKE :search OR g.order_city ILIKE :search OR g.order_country ILIKE :search OR CAST(f.order_id AS TEXT) = :search_exact)"
        )
        params["search"] = f"%{filters.search.strip()}%"
        params["search_exact"] = filters.search.strip()

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return where_sql, params


BASE_JOINS = """
FROM dataco.fact_order_items f
JOIN dataco.dim_date d      ON f.order_date_key = d.date_key
JOIN dataco.dim_product p   ON f.product_card_id = p.product_card_id
JOIN dataco.dim_geography g ON f.geo_key = g.geo_key
"""


def get_filter_options(db: Session) -> dict[str, Any]:
    markets = [r[0] for r in db.execute(text("SELECT DISTINCT market FROM dataco.dim_geography ORDER BY market")).all()]
    modes = [
        r[0]
        for r in db.execute(text("SELECT DISTINCT shipping_mode FROM dataco.fact_order_items ORDER BY shipping_mode")).all()
    ]
    departments = [
        r[0] for r in db.execute(text("SELECT DISTINCT department_name FROM dataco.dim_product ORDER BY department_name")).all()
    ]
    statuses = [
        r[0]
        for r in db.execute(text("SELECT DISTINCT delivery_status FROM dataco.fact_order_items ORDER BY delivery_status")).all()
    ]
    years = [
        int(r[0])
        for r in db.execute(
            text(
                """
                SELECT DISTINCT d.year
                FROM dataco.dim_date d
                WHERE EXISTS (SELECT 1 FROM dataco.fact_order_items f WHERE f.order_date_key = d.date_key)
                ORDER BY d.year
                """
            )
        ).all()
    ]
    return {
        "markets": markets,
        "shipping_modes": modes,
        "departments": departments,
        "delivery_statuses": statuses,
        "years": years,
    }


def get_overview(db: Session, filters: DataCoFilters) -> dict[str, Any]:
    where_sql, params = _build_where(filters)

    kpi_row = db.execute(
        text(
            f"""
            SELECT
                COUNT(*)::INT                                                   AS total_order_items,
                COUNT(DISTINCT f.order_id)::INT                                 AS total_orders,
                COALESCE(SUM(f.sales), 0)::FLOAT                                AS total_sales,
                COALESCE(SUM(f.item_total), 0)::FLOAT                           AS net_revenue,
                COALESCE(SUM(f.order_profit), 0)::FLOAT                         AS total_profit,
                COALESCE(AVG(f.item_total), 0)::FLOAT                           AS avg_order_item_value,
                COALESCE(100.0 * AVG(CASE WHEN f.late_delivery_risk THEN 1.0 ELSE 0.0 END), 0)::FLOAT AS late_delivery_rate_pct,
                COALESCE(AVG(f.days_shipping_real), 0)::FLOAT                   AS avg_shipping_days_real,
                COALESCE(AVG(f.days_shipment_scheduled), 0)::FLOAT              AS avg_shipping_days_scheduled,
                COALESCE(SUM(CASE WHEN f.order_profit < 0 THEN 1 ELSE 0 END), 0)::INT AS negative_profit_items
            {BASE_JOINS}
            {where_sql}
            """
        ),
        params,
    ).mappings().one()

    net_rev = float(kpi_row["net_revenue"])
    profit = float(kpi_row["total_profit"])
    margin = round((profit / net_rev * 100.0) if net_rev > 0 else 0.0, 2)

    kpis = {
        "total_order_items": int(kpi_row["total_order_items"]),
        "total_orders": int(kpi_row["total_orders"]),
        "total_sales": round(float(kpi_row["total_sales"]), 2),
        "net_revenue": round(net_rev, 2),
        "total_profit": round(profit, 2),
        "avg_order_item_value": round(float(kpi_row["avg_order_item_value"]), 2),
        "profit_margin_pct": margin,
        "late_delivery_rate_pct": round(float(kpi_row["late_delivery_rate_pct"]), 2),
        "avg_shipping_days_real": round(float(kpi_row["avg_shipping_days_real"]), 2),
        "avg_shipping_days_scheduled": round(float(kpi_row["avg_shipping_days_scheduled"]), 2),
        "negative_profit_items": int(kpi_row["negative_profit_items"]),
    }

    by_market_rows = db.execute(
        text(
            f"""
            SELECT
                g.market                                                        AS label,
                COALESCE(SUM(f.sales), 0)::FLOAT                                AS sales,
                COALESCE(SUM(f.order_profit), 0)::FLOAT                         AS profit,
                COUNT(*)::INT                                                   AS order_items,
                COALESCE(100.0 * AVG(CASE WHEN f.late_delivery_risk THEN 1.0 ELSE 0.0 END), 0)::FLOAT AS late_delivery_rate_pct
            {BASE_JOINS}
            {where_sql}
            GROUP BY g.market
            ORDER BY sales DESC
            """
        ),
        params,
    ).mappings().all()

    by_mode_rows = db.execute(
        text(
            f"""
            SELECT
                f.shipping_mode                                                 AS label,
                COALESCE(SUM(f.sales), 0)::FLOAT                                AS sales,
                COALESCE(SUM(f.order_profit), 0)::FLOAT                         AS profit,
                COUNT(*)::INT                                                   AS order_items,
                COALESCE(100.0 * AVG(CASE WHEN f.late_delivery_risk THEN 1.0 ELSE 0.0 END), 0)::FLOAT AS late_delivery_rate_pct,
                COALESCE(AVG(f.days_shipping_real), 0)::FLOAT                   AS avg_days_real,
                COALESCE(AVG(f.days_shipment_scheduled), 0)::FLOAT              AS avg_days_scheduled
            {BASE_JOINS}
            {where_sql}
            GROUP BY f.shipping_mode
            ORDER BY order_items DESC
            """
        ),
        params,
    ).mappings().all()

    return {
        "kpis": kpis,
        "by_market": [
            {
                "label": r["label"],
                "sales": round(r["sales"], 2),
                "profit": round(r["profit"], 2),
                "order_items": r["order_items"],
                "late_delivery_rate_pct": round(r["late_delivery_rate_pct"], 2),
            }
            for r in by_market_rows
        ],
        "by_shipping_mode": [
            {
                "label": r["label"],
                "sales": round(r["sales"], 2),
                "profit": round(r["profit"], 2),
                "order_items": r["order_items"],
                "late_delivery_rate_pct": round(r["late_delivery_rate_pct"], 2),
                "avg_days_real": round(r["avg_days_real"], 2),
                "avg_days_scheduled": round(r["avg_days_scheduled"], 2),
            }
            for r in by_mode_rows
        ],
    }


def get_trends(db: Session, filters: DataCoFilters) -> list[dict[str, Any]]:
    where_sql, params = _build_where(filters)
    rows = db.execute(
        text(
            f"""
            SELECT
                TO_CHAR(d.full_date, 'YYYY-MM')                                 AS period,
                COALESCE(SUM(f.sales), 0)::FLOAT                                AS sales,
                COALESCE(SUM(f.order_profit), 0)::FLOAT                         AS profit,
                COUNT(*)::INT                                                   AS order_items,
                COUNT(DISTINCT f.order_id)::INT                                 AS orders,
                COALESCE(100.0 * AVG(CASE WHEN f.late_delivery_risk THEN 1.0 ELSE 0.0 END), 0)::FLOAT AS late_delivery_rate_pct
            {BASE_JOINS}
            {where_sql}
            GROUP BY TO_CHAR(d.full_date, 'YYYY-MM')
            ORDER BY period ASC
            """
        ),
        params,
    ).mappings().all()

    return [
        {
            "period": r["period"],
            "sales": round(r["sales"], 2),
            "profit": round(r["profit"], 2),
            "order_items": r["order_items"],
            "orders": r["orders"],
            "late_delivery_rate_pct": round(r["late_delivery_rate_pct"], 2),
        }
        for r in rows
    ]


def get_logistics(db: Session, filters: DataCoFilters) -> dict[str, Any]:
    where_sql, params = _build_where(filters)

    status_rows = db.execute(
        text(
            f"""
            SELECT
                f.delivery_status                                               AS label,
                COALESCE(SUM(f.sales), 0)::FLOAT                                AS sales,
                COALESCE(SUM(f.order_profit), 0)::FLOAT                         AS profit,
                COUNT(*)::INT                                                   AS order_items,
                COALESCE(AVG(f.days_shipping_real), 0)::FLOAT                   AS avg_days_real,
                COALESCE(AVG(f.days_shipment_scheduled), 0)::FLOAT              AS avg_days_scheduled
            {BASE_JOINS}
            {where_sql}
            GROUP BY f.delivery_status
            ORDER BY order_items DESC
            """
        ),
        params,
    ).mappings().all()

    mode_rows = db.execute(
        text(
            f"""
            SELECT
                f.shipping_mode                                                 AS label,
                COALESCE(SUM(f.sales), 0)::FLOAT                                AS sales,
                COALESCE(SUM(f.order_profit), 0)::FLOAT                         AS profit,
                COUNT(*)::INT                                                   AS order_items,
                COALESCE(100.0 * AVG(CASE WHEN f.late_delivery_risk THEN 1.0 ELSE 0.0 END), 0)::FLOAT AS late_delivery_rate_pct,
                COALESCE(AVG(f.days_shipping_real), 0)::FLOAT                   AS avg_days_real,
                COALESCE(AVG(f.days_shipment_scheduled), 0)::FLOAT              AS avg_days_scheduled
            {BASE_JOINS}
            {where_sql}
            GROUP BY f.shipping_mode
            ORDER BY late_delivery_rate_pct DESC
            """
        ),
        params,
    ).mappings().all()

    region_rows = db.execute(
        text(
            f"""
            SELECT
                g.order_region                                                  AS label,
                COALESCE(SUM(f.sales), 0)::FLOAT                                AS sales,
                COALESCE(SUM(f.order_profit), 0)::FLOAT                         AS profit,
                COUNT(*)::INT                                                   AS order_items,
                COALESCE(100.0 * AVG(CASE WHEN f.late_delivery_risk THEN 1.0 ELSE 0.0 END), 0)::FLOAT AS late_delivery_rate_pct,
                COALESCE(AVG(f.days_shipping_real), 0)::FLOAT                   AS avg_days_real,
                COALESCE(AVG(f.days_shipment_scheduled), 0)::FLOAT              AS avg_days_scheduled
            {BASE_JOINS}
            {where_sql}
            GROUP BY g.order_region
            ORDER BY order_items DESC
            LIMIT 12
            """
        ),
        params,
    ).mappings().all()

    hist_rows = db.execute(
        text(
            f"""
            SELECT
                (f.days_shipping_real - f.days_shipment_scheduled)::INT AS delay_days,
                COUNT(*)::INT                                            AS order_items
            {BASE_JOINS}
            {where_sql}
            GROUP BY delay_days
            ORDER BY delay_days ASC
            """
        ),
        params,
    ).mappings().all()

    return {
        "by_delivery_status": [
            {
                "label": r["label"],
                "sales": round(r["sales"], 2),
                "profit": round(r["profit"], 2),
                "order_items": r["order_items"],
                "avg_days_real": round(r["avg_days_real"], 2),
                "avg_days_scheduled": round(r["avg_days_scheduled"], 2),
            }
            for r in status_rows
        ],
        "by_shipping_mode": [
            {
                "label": r["label"],
                "sales": round(r["sales"], 2),
                "profit": round(r["profit"], 2),
                "order_items": r["order_items"],
                "late_delivery_rate_pct": round(r["late_delivery_rate_pct"], 2),
                "avg_days_real": round(r["avg_days_real"], 2),
                "avg_days_scheduled": round(r["avg_days_scheduled"], 2),
            }
            for r in mode_rows
        ],
        "by_region": [
            {
                "label": r["label"],
                "sales": round(r["sales"], 2),
                "profit": round(r["profit"], 2),
                "order_items": r["order_items"],
                "late_delivery_rate_pct": round(r["late_delivery_rate_pct"], 2),
                "avg_days_real": round(r["avg_days_real"], 2),
                "avg_days_scheduled": round(r["avg_days_scheduled"], 2),
            }
            for r in region_rows
        ],
        "shipping_delay_histogram": [
            {"delay_days": f"{r['delay_days']:+d}d", "order_items": int(r["order_items"])}
            for r in hist_rows
        ],
    }


def get_products(db: Session, filters: DataCoFilters, limit: int = 20) -> dict[str, Any]:
    where_sql, params = _build_where(filters)

    dept_rows = db.execute(
        text(
            f"""
            SELECT
                p.department_name                                               AS label,
                COALESCE(SUM(f.sales), 0)::FLOAT                                AS sales,
                COALESCE(SUM(f.order_profit), 0)::FLOAT                         AS profit,
                COUNT(*)::INT                                                   AS order_items
            {BASE_JOINS}
            {where_sql}
            GROUP BY p.department_name
            ORDER BY sales DESC
            """
        ),
        params,
    ).mappings().all()

    top_rows = db.execute(
        text(
            f"""
            SELECT
                p.product_card_id                                               AS product_card_id,
                p.product_name                                                  AS product_name,
                p.category_id                                                   AS category_id,
                p.category_name                                                 AS category_name,
                p.department_name                                               AS department_name,
                p.product_price::FLOAT                                          AS product_price,
                COALESCE(SUM(f.item_quantity), 0)::INT                          AS units_sold,
                COALESCE(SUM(f.sales), 0)::FLOAT                                AS sales,
                COALESCE(SUM(f.order_profit), 0)::FLOAT                         AS profit,
                COALESCE(SUM(f.item_total), 0)::FLOAT                           AS net_revenue
            {BASE_JOINS}
            {where_sql}
            GROUP BY p.product_card_id, p.product_name, p.category_id, p.category_name, p.department_name, p.product_price
            ORDER BY sales DESC
            LIMIT :limit
            """
        ),
        {**params, "limit": limit},
    ).mappings().all()

    return {
        "by_department": [
            {
                "label": r["label"],
                "sales": round(r["sales"], 2),
                "profit": round(r["profit"], 2),
                "order_items": r["order_items"],
            }
            for r in dept_rows
        ],
        "top_products": [
            {
                "product_card_id": int(r["product_card_id"]),
                "product_name": r["product_name"],
                "category_id": int(r["category_id"]),
                "category_name": r["category_name"],
                "department_name": r["department_name"],
                "product_price": round(float(r["product_price"]), 2),
                "units_sold": int(r["units_sold"]),
                "sales": round(float(r["sales"]), 2),
                "profit": round(float(r["profit"]), 2),
                "profit_margin_pct": round((float(r["profit"]) / float(r["net_revenue"]) * 100.0) if r["net_revenue"] > 0 else 0.0, 2),
            }
            for r in top_rows
        ],
    }


ALLOWED_SORTS: dict[str, str] = {
    "order_ts_desc": "f.order_ts DESC, f.order_item_id DESC",
    "order_ts_asc": "f.order_ts ASC, f.order_item_id ASC",
    "sales_desc": "f.sales DESC, f.order_item_id DESC",
    "profit_asc": "f.order_profit ASC, f.order_item_id DESC",
    "profit_desc": "f.order_profit DESC, f.order_item_id DESC",
}


def get_orders_page(
    db: Session,
    filters: DataCoFilters,
    page: int = 1,
    page_size: int = 25,
    sort: str = "order_ts_desc",
) -> dict[str, Any]:
    where_sql, params = _build_where(filters, include_search=True)
    order_sql = ALLOWED_SORTS.get(sort, ALLOWED_SORTS["order_ts_desc"])
    offset = (page - 1) * page_size

    total = int(
        db.execute(text(f"SELECT COUNT(*)::INT {BASE_JOINS} {where_sql}"), params).scalar() or 0
    )

    rows = db.execute(
        text(
            f"""
            SELECT
                f.order_item_id,
                f.order_id,
                f.order_ts,
                f.shipping_ts,
                p.product_name,
                p.category_name,
                p.department_name,
                g.market,
                g.order_region,
                g.order_country,
                g.order_city,
                c.customer_segment,
                f.payment_type,
                f.shipping_mode,
                f.order_status,
                f.delivery_status,
                f.late_delivery_risk,
                f.days_shipping_real,
                f.days_shipment_scheduled,
                f.item_quantity,
                f.item_product_price::FLOAT AS item_product_price,
                f.sales::FLOAT              AS sales,
                f.item_discount::FLOAT      AS item_discount,
                f.item_total::FLOAT         AS item_total,
                f.order_profit::FLOAT       AS order_profit
            FROM dataco.fact_order_items f
            JOIN dataco.dim_date d      ON f.order_date_key = d.date_key
            JOIN dataco.dim_product p   ON f.product_card_id = p.product_card_id
            JOIN dataco.dim_geography g ON f.geo_key = g.geo_key
            JOIN dataco.dim_customer c  ON f.customer_id = c.customer_id
            {where_sql}
            ORDER BY {order_sql}
            LIMIT :limit OFFSET :offset
            """
        ),
        {**params, "limit": page_size, "offset": offset},
    ).mappings().all()

    return {
        "items": [dict(r) for r in rows],
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": math.ceil(total / page_size) if total > 0 else 0,
    }


def get_provenance(db: Session) -> dict[str, Any]:
    sources = db.execute(
        text(
            """
            SELECT
                source_id, display_name, source_url, licence, version_label,
                retrieval_date, file_name, file_size_bytes, sha256_checksum,
                encoding, grain_note, known_limits, approved
            FROM meta.source_registry
            ORDER BY display_name
            """
        )
    ).mappings().all()

    runs = db.execute(
        text(
            """
            SELECT
                run_id, source_id, pipeline_name, status, started_at,
                finished_at, rows_read, rows_loaded, rows_rejected,
                raw_object_key, error_message
            FROM meta.etl_runs
            ORDER BY started_at DESC
            LIMIT 25
            """
        )
    ).mappings().all()

    counts: dict[str, int] = {}
    for table in ("fact_order_items", "dim_date", "dim_product", "dim_customer", "dim_geography"):
        counts[f"dataco.{table}"] = int(
            db.execute(text(f"SELECT COUNT(*)::INT FROM dataco.{table}")).scalar() or 0
        )

    return {
        "sources": [dict(r) for r in sources],
        "etl_runs": [dict(r) for r in runs],
        "warehouse_row_counts": counts,
    }

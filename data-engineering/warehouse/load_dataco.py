"""Fast, idempotent PostgreSQL loader for the DataCo star schema.

Uses psycopg v3 COPY FROM STDIN into temp staging tables followed by
INSERT ... ON CONFLICT DO NOTHING so:
  * Loading 180,519 rows over the network to Neon takes seconds, not minutes.
  * Re-running the pipeline is safe and creates zero duplicates.
  * Every run (and any rejected row) is recorded in `meta.etl_runs` and
    `meta.etl_rejected_rows`.
"""

from __future__ import annotations

import io
import os
from pathlib import Path

import pandas as pd
import psycopg
from dotenv import load_dotenv

SOURCE_ID = "dataco_smart_supply_chain"
PIPELINE_NAME = "dataco_star_schema_etl"


def normalize_psycopg_url(url: str) -> str:
    """psycopg.connect() expects postgresql:// (not SQLAlchemy's +psycopg suffix)."""
    if url.startswith("postgresql+psycopg://"):
        return url.replace("postgresql+psycopg://", "postgresql://", 1)
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql://", 1)
    return url


def _copy_dataframe(cur: psycopg.Cursor, table_name: str, columns: list[str], df: pd.DataFrame) -> None:
    """Stream a DataFrame directly into a table via PostgreSQL COPY FROM STDIN."""
    if df.empty:
        return
    buf = io.StringIO()
    df[columns].to_csv(buf, index=False, header=False, na_rep="\\N")
    buf.seek(0)
    col_list = ", ".join(columns)
    with cur.copy(f"COPY {table_name} ({col_list}) FROM STDIN WITH (FORMAT CSV, NULL '\\N')") as copy:
        while chunk := buf.read(65536):
            copy.write(chunk)


def load_dataco_to_postgres(
    valid_df: pd.DataFrame,
    rejected_df: pd.DataFrame,
    dim_date: pd.DataFrame,
    dim_product: pd.DataFrame,
    dim_customer: pd.DataFrame,
    dim_geography: pd.DataFrame,
    rows_read: int,
    raw_object_key: str | None = None,
) -> dict[str, int]:
    """Load dimensions, facts, and ETL audit records in one transaction."""
    load_dotenv()
    raw_url = os.getenv("DATABASE_URL")
    if not raw_url:
        raise RuntimeError("DATABASE_URL is not set in environment or .env.")

    conn_url = normalize_psycopg_url(raw_url)
    with psycopg.connect(conn_url) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO meta.etl_runs (source_id, pipeline_name, status, rows_read, raw_object_key)
                VALUES (%s, %s, 'running', %s, %s)
                RETURNING run_id;
                """,
                (SOURCE_ID, PIPELINE_NAME, rows_read, raw_object_key),
            )
            run_id = cur.fetchone()[0]
            conn.commit()

        try:
            with conn.cursor() as cur:
                # 1. dim_date
                cur.execute("CREATE TEMP TABLE stg_dim_date (LIKE dataco.dim_date) ON COMMIT DROP;")
                date_cols = [
                    "date_key",
                    "full_date",
                    "year",
                    "quarter",
                    "month",
                    "month_name",
                    "day",
                    "day_of_week",
                    "day_name",
                    "is_weekend",
                ]
                _copy_dataframe(cur, "stg_dim_date", date_cols, dim_date)
                cur.execute(
                    f"""
                    INSERT INTO dataco.dim_date ({", ".join(date_cols)})
                    SELECT {", ".join(date_cols)} FROM stg_dim_date
                    ON CONFLICT (date_key) DO NOTHING;
                    """
                )

                # 2. dim_product
                cur.execute("CREATE TEMP TABLE stg_dim_product (LIKE dataco.dim_product) ON COMMIT DROP;")
                prod_cols = [
                    "product_card_id",
                    "product_name",
                    "category_id",
                    "category_name",
                    "department_id",
                    "department_name",
                    "product_price",
                    "product_image",
                ]
                _copy_dataframe(cur, "stg_dim_product", prod_cols, dim_product)
                cur.execute(
                    f"""
                    INSERT INTO dataco.dim_product ({", ".join(prod_cols)})
                    SELECT {", ".join(prod_cols)} FROM stg_dim_product
                    ON CONFLICT (product_card_id) DO NOTHING;
                    """
                )

                # 3. dim_customer (pseudonymous only — NO PII)
                cur.execute("CREATE TEMP TABLE stg_dim_customer (LIKE dataco.dim_customer) ON COMMIT DROP;")
                cust_cols = [
                    "customer_id",
                    "customer_segment",
                    "customer_city",
                    "customer_state",
                    "customer_country",
                ]
                _copy_dataframe(cur, "stg_dim_customer", cust_cols, dim_customer)
                cur.execute(
                    f"""
                    INSERT INTO dataco.dim_customer ({", ".join(cust_cols)})
                    SELECT {", ".join(cust_cols)} FROM stg_dim_customer
                    ON CONFLICT (customer_id) DO NOTHING;
                    """
                )

                # 4. dim_geography
                geo_cols = ["market", "order_region", "order_country", "order_state", "order_city"]
                cur.execute(
                    """
                    CREATE TEMP TABLE stg_dim_geo (
                        market        TEXT NOT NULL,
                        order_region  TEXT NOT NULL,
                        order_country TEXT NOT NULL,
                        order_state   TEXT NOT NULL,
                        order_city    TEXT NOT NULL
                    ) ON COMMIT DROP;
                    """
                )
                _copy_dataframe(cur, "stg_dim_geo", geo_cols, dim_geography)
                cur.execute(
                    f"""
                    INSERT INTO dataco.dim_geography ({", ".join(geo_cols)})
                    SELECT {", ".join(geo_cols)} FROM stg_dim_geo
                    ON CONFLICT (market, order_region, order_country, order_state, order_city) DO NOTHING;
                    """
                )

                # Fetch geo_key lookup table from warehouse
                cur.execute(
                    "SELECT geo_key, market, order_region, order_country, order_state, order_city FROM dataco.dim_geography;"
                )
                geo_lookup = pd.DataFrame(cur.fetchall(), columns=["geo_key", *geo_cols])

                # Attach geo_key and etl_run_id to valid rows
                facts = valid_df.merge(geo_lookup, on=geo_cols, how="left", validate="many_to_one")
                if facts["geo_key"].isna().any():
                    raise RuntimeError("Failed to resolve geo_key for one or more rows.")
                facts["geo_key"] = facts["geo_key"].astype(int)
                facts["etl_run_id"] = run_id

                # Format timestamps cleanly for COPY and round money/rate cols
                facts["order_ts"] = facts["order_ts"].dt.strftime("%Y-%m-%d %H:%M:%S")
                facts["shipping_ts"] = facts["shipping_ts"].dt.strftime("%Y-%m-%d %H:%M:%S")
                facts["shipping_date_key"] = facts["shipping_date_key"].astype("Int64")
                for col in ["item_product_price", "sales", "item_discount", "item_total", "order_profit"]:
                    facts[col] = facts[col].round(2)
                facts["item_discount_rate"] = facts["item_discount_rate"].round(4)
                facts["item_profit_ratio"] = facts["item_profit_ratio"].round(4)

                # 5. fact_order_items via staging + COPY + ON CONFLICT DO NOTHING
                fact_cols = [
                    "order_item_id",
                    "order_id",
                    "order_date_key",
                    "shipping_date_key",
                    "order_ts",
                    "shipping_ts",
                    "product_card_id",
                    "customer_id",
                    "geo_key",
                    "payment_type",
                    "shipping_mode",
                    "order_status",
                    "delivery_status",
                    "late_delivery_risk",
                    "days_shipping_real",
                    "days_shipment_scheduled",
                    "item_quantity",
                    "item_product_price",
                    "sales",
                    "item_discount",
                    "item_discount_rate",
                    "item_total",
                    "order_profit",
                    "item_profit_ratio",
                    "etl_run_id",
                ]
                cur.execute("CREATE TEMP TABLE stg_fact_order_items (LIKE dataco.fact_order_items) ON COMMIT DROP;")
                _copy_dataframe(cur, "stg_fact_order_items", fact_cols, facts)
                cur.execute(
                    f"""
                    INSERT INTO dataco.fact_order_items ({", ".join(fact_cols)})
                    SELECT {", ".join(fact_cols)} FROM stg_fact_order_items
                    ON CONFLICT (order_item_id) DO NOTHING;
                    """
                )
                rows_loaded = cur.rowcount

                # 6. Log rejected rows (if any)
                if not rejected_df.empty:
                    rej = rejected_df.copy()
                    rej["run_id"] = run_id
                    rej_cols = ["run_id", "source_row_num", "natural_key", "reason_code", "reason_detail"]
                    _copy_dataframe(cur, "meta.etl_rejected_rows", rej_cols, rej)

                # 7. Mark ETL run succeeded
                cur.execute(
                    """
                    UPDATE meta.etl_runs
                    SET status = 'succeeded',
                        finished_at = NOW(),
                        rows_loaded = %s,
                        rows_rejected = %s
                    WHERE run_id = %s;
                    """,
                    (rows_loaded, len(rejected_df), run_id),
                )
            conn.commit()
            return {
                "run_id": run_id,
                "rows_read": rows_read,
                "rows_loaded": rows_loaded,
                "rows_rejected": len(rejected_df),
                "dim_date": len(dim_date),
                "dim_product": len(dim_product),
                "dim_customer": len(dim_customer),
                "dim_geography": len(dim_geography),
            }
        except Exception as exc:
            conn.rollback()
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE meta.etl_runs
                    SET status = 'failed',
                        finished_at = NOW(),
                        error_message = %s
                    WHERE run_id = %s;
                    """,
                    (f"{type(exc).__name__}: {str(exc)[:500]}", run_id),
                )
            conn.commit()
            raise

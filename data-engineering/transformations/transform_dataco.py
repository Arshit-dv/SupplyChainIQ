"""Transformation step for DataCo Smart Supply Chain.

Enforces Phase 0 audit rules:
  * Drops PII columns (names, emails, passwords, streets, zipcodes, lat/lon).
  * Drops 100%-null (Product Description), sparse (Order Zipcode), and constant
    (Product Status) columns.
  * Drops 6 redundant 100%-identical duplicate alias columns.
  * Trims leading/trailing whitespace across all string columns.
  * Parses order & shipping timestamps and computes YYYYMMDD date keys.
"""

from __future__ import annotations

import pandas as pd

# Canonical raw column -> warehouse column mapping
COLUMN_RENAME_MAP: dict[str, str] = {
    "Order Item Id": "order_item_id",
    "Order Id": "order_id",
    "order date (DateOrders)": "order_ts",
    "shipping date (DateOrders)": "shipping_ts",
    "Order Item Cardprod Id": "product_card_id",
    "Product Name": "product_name",
    "Category Id": "category_id",
    "Category Name": "category_name",
    "Department Id": "department_id",
    "Department Name": "department_name",
    "Product Image": "product_image",
    "Order Item Product Price": "item_product_price",
    "Customer Id": "customer_id",
    "Customer Segment": "customer_segment",
    "Customer City": "customer_city",
    "Customer State": "customer_state",
    "Customer Country": "customer_country",
    "Market": "market",
    "Order Region": "order_region",
    "Order Country": "order_country",
    "Order State": "order_state",
    "Order City": "order_city",
    "Type": "payment_type",
    "Shipping Mode": "shipping_mode",
    "Order Status": "order_status",
    "Delivery Status": "delivery_status",
    "Late_delivery_risk": "late_delivery_risk",
    "Days for shipping (real)": "days_shipping_real",
    "Days for shipment (scheduled)": "days_shipment_scheduled",
    "Order Item Quantity": "item_quantity",
    "Sales": "sales",
    "Order Item Discount": "item_discount",
    "Order Item Discount Rate": "item_discount_rate",
    "Order Item Total": "item_total",
    "Order Profit Per Order": "order_profit",
    "Order Item Profit Ratio": "item_profit_ratio",
}

STRING_COLUMNS: list[str] = [
    "product_name",
    "category_name",
    "department_name",
    "product_image",
    "customer_segment",
    "customer_city",
    "customer_state",
    "customer_country",
    "market",
    "order_region",
    "order_country",
    "order_state",
    "order_city",
    "payment_type",
    "shipping_mode",
    "order_status",
    "delivery_status",
]


def transform_dataco(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Select canonical columns, drop PII/junk/aliases, trim strings, parse dates."""
    missing = [col for col in COLUMN_RENAME_MAP if col not in raw_df.columns]
    if missing:
        raise ValueError(f"Missing required raw columns: {missing}")

    keep_cols = list(COLUMN_RENAME_MAP.keys())
    has_row_num = "_source_row_num" in raw_df.columns
    if has_row_num:
        keep_cols.append("_source_row_num")

    df = raw_df[keep_cols].rename(columns=COLUMN_RENAME_MAP).copy()

    # Trim whitespace on string columns (fixes e.g. 'West of USA ', 'Smart watch ')
    for col in STRING_COLUMNS:
        df[col] = df[col].astype("string").str.strip()

    # Parse timestamps safely (coerce invalid to NaT so validation logs them)
    df["order_ts"] = pd.to_datetime(df["order_ts"], errors="coerce")
    df["shipping_ts"] = pd.to_datetime(df["shipping_ts"], errors="coerce")

    # Convert numeric columns explicitly
    int_cols = [
        "order_item_id",
        "order_id",
        "product_card_id",
        "category_id",
        "department_id",
        "customer_id",
        "days_shipping_real",
        "days_shipment_scheduled",
        "item_quantity",
    ]
    for col in int_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    float_cols = [
        "item_product_price",
        "sales",
        "item_discount",
        "item_discount_rate",
        "item_total",
        "order_profit",
        "item_profit_ratio",
    ]
    for col in float_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Late delivery risk: keep numeric/nullable until validation, then cast to bool
    df["late_delivery_risk"] = pd.to_numeric(df["late_delivery_risk"], errors="coerce")

    # Date keys (YYYYMMDD) for dim_date joins
    df["order_date_key"] = df["order_ts"].dt.strftime("%Y%m%d").astype("float").astype("Int64")
    df["shipping_date_key"] = df["shipping_ts"].dt.strftime("%Y%m%d").astype("float").astype("Int64")

    return df


def build_dim_date(valid_df: pd.DataFrame) -> pd.DataFrame:
    """Build dim_date covering every order and shipping date present in valid rows."""
    order_dates = valid_df["order_ts"].dt.normalize().dropna()
    ship_dates = valid_df["shipping_ts"].dt.normalize().dropna()
    all_dates = pd.Series(pd.concat([order_dates, ship_dates]).unique()).sort_values().reset_index(drop=True)

    return pd.DataFrame(
        {
            "date_key": all_dates.dt.strftime("%Y%m%d").astype(int),
            "full_date": all_dates.dt.date,
            "year": all_dates.dt.year.astype(int),
            "quarter": all_dates.dt.quarter.astype(int),
            "month": all_dates.dt.month.astype(int),
            "month_name": all_dates.dt.month_name(),
            "day": all_dates.dt.day.astype(int),
            "day_of_week": (all_dates.dt.dayofweek + 1).astype(int),  # ISO 1=Mon..7=Sun
            "day_name": all_dates.dt.day_name(),
            "is_weekend": all_dates.dt.dayofweek >= 5,
        }
    )


def build_dim_product(valid_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "product_card_id",
        "product_name",
        "category_id",
        "category_name",
        "department_id",
        "department_name",
        "item_product_price",
        "product_image",
    ]
    dim = (
        valid_df[cols]
        .rename(columns={"item_product_price": "product_price"})
        .drop_duplicates(subset=["product_card_id"], keep="first")
        .sort_values("product_card_id")
        .reset_index(drop=True)
    )
    dim["product_card_id"] = dim["product_card_id"].astype(int)
    dim["category_id"] = dim["category_id"].astype(int)
    dim["department_id"] = dim["department_id"].astype(int)
    dim["product_price"] = dim["product_price"].round(2)
    return dim


def build_dim_customer(valid_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "customer_id",
        "customer_segment",
        "customer_city",
        "customer_state",
        "customer_country",
    ]
    dim = (
        valid_df[cols]
        .drop_duplicates(subset=["customer_id"], keep="first")
        .sort_values("customer_id")
        .reset_index(drop=True)
    )
    dim["customer_id"] = dim["customer_id"].astype(int)
    return dim


def build_dim_geography(valid_df: pd.DataFrame) -> pd.DataFrame:
    cols = ["market", "order_region", "order_country", "order_state", "order_city"]
    return (
        valid_df[cols]
        .drop_duplicates(subset=cols, keep="first")
        .sort_values(cols)
        .reset_index(drop=True)
    )

"""Validation gate for transformed DataCo rows.

Never silently drops bad rows: returns (valid_df, rejected_df) where rejected_df
records source_row_num, natural_key, reason_code, and reason_detail for insertion
into `meta.etl_rejected_rows`.
"""

from __future__ import annotations

import pandas as pd

REQUIRED_NON_NULL_COLS = [
    "order_item_id",
    "order_id",
    "order_ts",
    "product_card_id",
    "product_name",
    "category_id",
    "category_name",
    "department_id",
    "department_name",
    "customer_id",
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
]


def validate_dataco(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split transformed DataFrame into (valid_df, rejected_df) with explicit reasons."""
    work = df.copy()
    if "_source_row_num" not in work.columns:
        work["_source_row_num"] = range(1, len(work) + 1)

    reject_mask = pd.Series(False, index=work.index)
    reason_code = pd.Series("", index=work.index, dtype="object")
    reason_detail = pd.Series("", index=work.index, dtype="object")

    def flag(mask: pd.Series, code: str, detail: str) -> None:
        nonlocal reject_mask
        new_bad = mask.fillna(False) & ~reject_mask
        reason_code.loc[new_bad] = code
        reason_detail.loc[new_bad] = detail
        reject_mask = reject_mask | new_bad

    # 1. Missing required values
    null_any = work[REQUIRED_NON_NULL_COLS].isna().any(axis=1)
    flag(null_any, "MISSING_REQUIRED", "One or more required fields are null or unparseable.")

    # 2. Duplicate primary key (order_item_id) — keep first valid occurrence
    dup_pk = work["order_item_id"].notna() & work.duplicated(subset=["order_item_id"], keep="first")
    flag(dup_pk, "DUPLICATE_PK", "Duplicate order_item_id encountered.")

    # 3. Invalid numeric ranges
    flag(work["item_quantity"] <= 0, "INVALID_QUANTITY", "item_quantity must be > 0.")
    flag(work["item_product_price"] < 0, "INVALID_PRICE", "item_product_price must be >= 0.")
    flag(work["item_discount"] < 0, "INVALID_DISCOUNT", "item_discount must be >= 0.")
    flag(work["item_discount_rate"] < 0, "INVALID_DISCOUNT_RATE", "item_discount_rate must be >= 0.")
    flag(~work["late_delivery_risk"].isin([0, 1]), "INVALID_TARGET", "late_delivery_risk must be 0 or 1.")

    # 4. Impossible timestamp ordering
    bad_dates = work["shipping_ts"].notna() & work["order_ts"].notna() & (work["shipping_ts"] < work["order_ts"])
    flag(bad_dates, "INVALID_DATE_ORDER", "shipping_ts is earlier than order_ts.")

    rejected_df = pd.DataFrame(
        {
            "source_row_num": work.loc[reject_mask, "_source_row_num"].astype(int),
            "natural_key": work.loc[reject_mask, "order_item_id"].astype(str),
            "reason_code": reason_code.loc[reject_mask],
            "reason_detail": reason_detail.loc[reject_mask],
        }
    ).reset_index(drop=True)

    valid_df = work.loc[~reject_mask].drop(columns=["_source_row_num"]).copy()

    # Final strict warehouse types for valid rows
    for col in [
        "order_item_id",
        "order_id",
        "product_card_id",
        "category_id",
        "department_id",
        "customer_id",
        "days_shipping_real",
        "days_shipment_scheduled",
        "item_quantity",
        "order_date_key",
    ]:
        valid_df[col] = valid_df[col].astype(int)

    valid_df["late_delivery_risk"] = valid_df["late_delivery_risk"].astype(int).astype(bool)

    return valid_df.reset_index(drop=True), rejected_df

"""Method B: Unsupervised Order Line-Item Anomaly Detection.

Combines Isolation Forest with a transparent Tukey IQR (1.5x IQR) baseline.
Strictly avoids labeling statistical anomalies as fraud or error; surfaces
underlying `order_item_id` / `order_id` source records for human inspection.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import RobustScaler

ANOMALY_FEATURES = [
    "sales",
    "item_discount_rate",
    "order_profit",
    "item_profit_ratio",
    "item_quantity",
    "shipping_delay_days",
]


def _prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()
    is_canceled = work["delivery_status"] == "Shipping canceled"
    delay = (work["days_shipping_real"] - work["days_shipment_scheduled"]).astype(float)
    work["shipping_delay_days"] = np.where(is_canceled, 0.0, delay)
    return work


def run_anomaly_detection(
    df: pd.DataFrame,
    contamination: float = 0.01,
    top_n: int = 25,
    random_state: int = 42,
) -> dict[str, Any]:
    """Detect statistical outliers using Isolation Forest + IQR baseline."""
    work = _prepare_features(df)
    X_raw = work[ANOMALY_FEATURES].astype(float)

    # RobustScaler handles skewed monetary/profit tails better than mean/std
    scaler = RobustScaler()
    X_scaled = scaler.fit_transform(X_raw)

    iso = IsolationForest(
        n_estimators=150,
        contamination=contamination,
        random_state=random_state,
        n_jobs=-1,
    )
    preds = iso.fit_predict(X_scaled)
    # decision_function: higher = more normal, negative = more anomalous; invert for intuitive score
    anomaly_score = -iso.decision_function(X_scaled)

    # Transparent Tukey 1.5x IQR baseline per feature
    iqr_flags = pd.DataFrame(index=work.index)
    feature_summary: list[dict[str, Any]] = []
    medians = X_raw.median()
    iqrs = (X_raw.quantile(0.75) - X_raw.quantile(0.25)).replace(0, 1.0)

    for col in ANOMALY_FEATURES:
        q1 = float(X_raw[col].quantile(0.25))
        q3 = float(X_raw[col].quantile(0.75))
        iqr = q3 - q1
        low = q1 - 1.5 * iqr
        high = q3 + 1.5 * iqr
        flagged = (X_raw[col] < low) | (X_raw[col] > high)
        iqr_flags[col] = flagged
        feature_summary.append(
            {
                "feature": col,
                "q1": round(q1, 3),
                "q3": round(q3, 3),
                "iqr_low": round(low, 3),
                "iqr_high": round(high, 3),
                "iqr_outlier_count": int(flagged.sum()),
                "iforest_flagged_pct": round(float(flagged[preds == -1].mean() * 100.0) if (preds == -1).any() else 0.0, 1),
            }
        )

    work["is_iforest_anomaly"] = preds == -1
    work["anomaly_score"] = anomaly_score
    work["iqr_flag_count"] = iqr_flags.sum(axis=1)
    work["is_iqr_multi_outlier"] = work["iqr_flag_count"] >= 2

    total_rows = len(work)
    iforest_count = int(work["is_iforest_anomaly"].sum())
    iqr_multi_count = int(work["is_iqr_multi_outlier"].sum())
    overlap_count = int((work["is_iforest_anomaly"] & work["is_iqr_multi_outlier"]).sum())

    # Top N most anomalous records with human-readable driver explanation
    top_df = work[work["is_iforest_anomaly"]].sort_values("anomaly_score", ascending=False).head(top_n)
    robust_z = ((X_raw.loc[top_df.index] - medians) / iqrs).abs()

    records: list[dict[str, Any]] = []
    for idx, row in top_df.iterrows():
        z_row = robust_z.loc[idx].sort_values(ascending=False)
        top_drivers = [f"{col} ({row[col]:.2f})" for col in z_row.head(2).index]
        records.append(
            {
                "order_item_id": int(row["order_item_id"]),
                "order_id": int(row["order_id"]),
                "order_date": str(pd.to_datetime(row["order_ts"]).date()),
                "product_name": str(row["product_name"]),
                "market": str(row["market"]),
                "shipping_mode": str(row["shipping_mode"]),
                "delivery_status": str(row["delivery_status"]),
                "sales": round(float(row["sales"]), 2),
                "order_profit": round(float(row["order_profit"]), 2),
                "item_discount_rate": round(float(row["item_discount_rate"]), 4),
                "item_quantity": int(row["item_quantity"]),
                "shipping_delay_days": int(row["shipping_delay_days"]),
                "anomaly_score": round(float(row["anomaly_score"]), 4),
                "iqr_flag_count": int(row["iqr_flag_count"]),
                "top_drivers": top_drivers,
            }
        )

    return {
        "method": "Isolation Forest + Tukey IQR Baseline",
        "grain": "order_item_id",
        "rows_evaluated": int(total_rows),
        "contamination": contamination,
        "iforest_anomaly_count": iforest_count,
        "iforest_anomaly_rate_pct": round(iforest_count / total_rows * 100.0, 2),
        "iqr_multi_outlier_count": iqr_multi_count,
        "overlap_with_iqr_multi": overlap_count,
        "features_used": ANOMALY_FEATURES,
        "feature_summary": feature_summary,
        "top_records": records,
        "notes": (
            "Anomalies indicate statistical outliers in sales, profit, discount, quantity, or shipping delay — "
            "not confirmed fraud or data errors. Inspect source order_item_id records before acting."
        ),
    }

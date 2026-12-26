"""Method C: Customer RFM + Logistics Clustering (K-Means).

Aggregates DataCo line items strictly to the `customer_id` grain (20,652 customers),
scales features with StandardScaler, evaluates k in [2..8] using Silhouette score
and inertia, and returns interpretable cluster profiles.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

FEATURE_COLS = [
    "recency_days",
    "order_frequency",
    "monetary_sales",
    "avg_discount_rate",
    "late_delivery_rate",
]


def build_customer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate line-item DataFrame to customer_id grain with RFM + logistics metrics."""
    work = df.copy()
    work["order_ts"] = pd.to_datetime(work["order_ts"])
    ref_date = work["order_ts"].max() + pd.Timedelta(days=1)
    work["is_late_non_canceled"] = np.where(
        work["delivery_status"] == "Shipping canceled",
        np.nan,
        work["late_delivery_risk"].astype(float),
    )

    grouped = (
        work.groupby("customer_id", as_index=False)
        .agg(
            last_order_ts=("order_ts", "max"),
            order_frequency=("order_id", "nunique"),
            line_items=("order_item_id", "count"),
            monetary_sales=("sales", "sum"),
            total_profit=("order_profit", "sum"),
            avg_discount_rate=("item_discount_rate", "mean"),
            late_delivery_rate=("is_late_non_canceled", "mean"),
            customer_segment=("customer_segment", "first"),
        )
    )
    grouped["recency_days"] = (ref_date - grouped["last_order_ts"]).dt.days.astype(float)
    grouped["late_delivery_rate"] = grouped["late_delivery_rate"].fillna(0.0)
    return grouped


def _label_cluster(row: pd.Series, overall: pd.Series) -> str:
    """Assign a distinct, data-driven label from cluster centroids vs overall medians."""
    high_freq = row["order_frequency"] >= max(overall["order_frequency"] * 1.5, 4.0)
    mid_freq = row["order_frequency"] >= max(overall["order_frequency"], 2.0)
    dormant = row["recency_days"] >= max(overall["recency_days"] * 1.5, 365.0)
    high_discount = row["avg_discount_rate"] >= max(overall["avg_discount_rate"] * 1.25, 0.13)
    very_late = row["late_delivery_rate"] >= 0.75
    very_ontime = row["late_delivery_rate"] <= 0.15

    if high_freq and not dormant:
        return "High-Value Repeat Customers"
    if dormant and mid_freq:
        return "Dormant Mid-Value Buyers"
    if dormant:
        return "Dormant Occasional Buyers"

    # Recent / lower-frequency cohorts split cleanly by discount sensitivity & delivery outcome
    discount_tag = "Discount-Driven" if high_discount else "Full-Price"
    if very_late:
        return f"Recent {discount_tag}, Late-Delivered"
    if very_ontime:
        return f"Recent {discount_tag}, On-Time"
    return f"Recent {discount_tag}, Mixed Delivery"


def run_customer_clustering(
    df: pd.DataFrame,
    k_range: range = range(2, 8),
    random_state: int = 42,
) -> dict[str, Any]:
    """Run scaled K-Means clustering across candidate k and return evaluation + profiles."""
    cust_df = build_customer_features(df)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(cust_df[FEATURE_COLS])

    # Use a deterministic sample for Silhouette calculation if >12k rows to keep runtime fast
    sample_size = min(10_000, len(cust_df))
    evaluations: list[dict[str, Any]] = []
    models: dict[int, KMeans] = {}

    for k in k_range:
        km = KMeans(n_clusters=k, n_init=10, random_state=random_state)
        labels = km.fit_predict(X_scaled)
        sil = float(silhouette_score(X_scaled, labels, sample_size=sample_size, random_state=random_state))
        evaluations.append(
            {
                "k": int(k),
                "silhouette_score": round(sil, 4),
                "inertia": round(float(km.inertia_), 1),
            }
        )
        models[k] = km

    # Prefer k >= 3 if silhouette is within 0.02 of k=2 so segments are actionable, else highest silhouette
    best_eval = max(evaluations, key=lambda e: e["silhouette_score"])
    k3_plus = [e for e in evaluations if e["k"] >= 3]
    if k3_plus:
        best_k3_plus = max(k3_plus, key=lambda e: e["silhouette_score"])
        if best_eval["k"] == 2 and (best_eval["silhouette_score"] - best_k3_plus["silhouette_score"]) <= 0.04:
            chosen_eval = best_k3_plus
        else:
            chosen_eval = best_eval
    else:
        chosen_eval = best_eval

    chosen_k = chosen_eval["k"]
    cust_df["cluster_id"] = models[chosen_k].labels_
    overall_medians = cust_df[FEATURE_COLS].median()

    profiles: list[dict[str, Any]] = []
    total_customers = len(cust_df)
    for cid, grp in cust_df.groupby("cluster_id"):
        means = grp[FEATURE_COLS].mean()
        top_seg = str(grp["customer_segment"].mode().iloc[0]) if not grp["customer_segment"].empty else "Unknown"
        profiles.append(
            {
                "cluster_id": int(cid),
                "label": _label_cluster(means, overall_medians),
                "customer_count": int(len(grp)),
                "share_pct": round(len(grp) / total_customers * 100.0, 2),
                "avg_recency_days": round(float(means["recency_days"]), 1),
                "avg_order_frequency": round(float(means["order_frequency"]), 2),
                "avg_monetary_sales": round(float(means["monetary_sales"]), 2),
                "avg_discount_rate": round(float(means["avg_discount_rate"]), 4),
                "avg_late_delivery_rate": round(float(means["late_delivery_rate"]), 4),
                "top_segment": top_seg,
            }
        )
    profiles.sort(key=lambda p: p["avg_monetary_sales"], reverse=True)

    return {
        "method": "K-Means Clustering (StandardScaler)",
        "grain": "customer_id",
        "customer_count": int(total_customers),
        "features_used": FEATURE_COLS,
        "selected_k": int(chosen_k),
        "selected_silhouette": chosen_eval["silhouette_score"],
        "k_evaluations": evaluations,
        "clusters": profiles,
        "notes": (
            "Late-delivery rate excludes 'Shipping canceled' rows. "
            "Features standardized via StandardScaler before Euclidean K-Means."
        ),
    }

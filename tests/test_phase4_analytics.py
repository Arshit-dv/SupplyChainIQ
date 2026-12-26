"""Unit tests for Phase 4 data mining modules (Methods B, C, D, E)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ANALYTICS_ROOT = Path(__file__).resolve().parents[1] / "analytics"
for sub in ("clustering", "association", "anomaly-detection", "forecasting"):
    p = str(ANALYTICS_ROOT / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from basket_rules import run_basket_association  # noqa: E402
from customer_clustering import run_customer_clustering  # noqa: E402
from demand_forecasting import run_demand_forecasting  # noqa: E402
from order_anomalies import run_anomaly_detection  # noqa: E402


def _synthetic_dataco(n_months: int = 30) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    rows = []
    item_id = 1
    order_id = 100
    dates = pd.date_range("2015-01-01", periods=n_months, freq="MS")
    products = [
        ("Running Shoe", 13, "Electronics", "Footwear"),
        ("Trail Tent", 37, "Electronics", "Outdoors"),
        ("Water Bottle", 20, "Accessories", "Fitness"),
        ("Golf Glove", 21, "Golf", "Golf"),
    ]
    for d in dates:
        for day_offset in range(22):
            ts = d + pd.Timedelta(days=day_offset)
            order_id += 1
            cust_id = int(rng.integers(1, 61))
            n_items = 2 if day_offset % 2 == 0 else 1
            for j in range(n_items):
                pname, cid, cname, dname = products[(day_offset + j) % len(products)]
                sales = float(rng.uniform(40, 220))
                if item_id == 15:
                    sales = 2500.0  # clear outlier
                rows.append(
                    {
                        "order_item_id": item_id,
                        "order_id": order_id,
                        "order_ts": ts,
                        "product_card_id": cid * 10 + j,
                        "product_name": pname,
                        "category_id": cid,
                        "category_name": cname,
                        "department_name": dname,
                        "customer_id": cust_id,
                        "customer_segment": "Consumer" if cust_id % 2 == 0 else "Corporate",
                        "market": "Europe",
                        "shipping_mode": "Standard Class",
                        "delivery_status": "Late delivery" if day_offset % 3 == 0 else "Advance shipping",
                        "late_delivery_risk": day_offset % 3 == 0,
                        "days_shipping_real": 5 if day_offset % 3 == 0 else 2,
                        "days_shipment_scheduled": 4,
                        "item_quantity": int(rng.integers(1, 4)),
                        "sales": sales,
                        "item_discount_rate": 0.05 if day_offset % 4 else 0.25,
                        "order_profit": sales * 0.2 if item_id != 15 else -900.0,
                        "item_profit_ratio": 0.2 if item_id != 15 else -0.36,
                    }
                )
                item_id += 1
    return pd.DataFrame(rows)


def test_customer_clustering_outputs_profiles_and_silhouette() -> None:
    df = _synthetic_dataco()
    res = run_customer_clustering(df, k_range=range(2, 5))
    assert res["grain"] == "customer_id"
    assert res["selected_k"] >= 2
    assert -1.0 <= res["selected_silhouette"] <= 1.0
    assert sum(c["customer_count"] for c in res["clusters"]) == res["customer_count"]


def test_basket_association_disambiguates_electronics() -> None:
    df = _synthetic_dataco()
    res = run_basket_association(df)
    assert res["grain"].startswith("order_id")
    assert res["category_level"]["multi_item_orders"] > 0
    # Verify both Electronics categories remain distinct
    labels = {
        item
        for r in res["category_level"]["rules"]
        for item in (r["antecedents"] + r["consequents"])
    }
    if labels:
        assert all("[" in lbl for lbl in labels)


def test_anomaly_detection_surfaces_evidence_without_fraud_claim() -> None:
    df = _synthetic_dataco()
    res = run_anomaly_detection(df, contamination=0.02, top_n=5)
    assert res["rows_evaluated"] == len(df)
    assert len(res["top_records"]) == 5
    assert "not confirmed fraud" in res["notes"].lower()


def test_demand_forecasting_chronological_split() -> None:
    df = _synthetic_dataco(n_months=30)
    res = run_demand_forecasting(df, holdout_months=6)
    sales_fc = res["sales_forecast"]
    assert sales_fc["test_months"] == 6
    assert sales_fc["train_months"] == 24
    assert "holt_winters" in sales_fc["models"]
    assert "seasonal_naive" in sales_fc["models"]
    # Verify chronological order: all train points precede test points
    splits = [p["split"] for p in sales_fc["series"]]
    first_test = splits.index("test")
    assert all(s == "train" for s in splits[:first_test])
    assert all(s == "test" for s in splits[first_test:])

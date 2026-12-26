"""Run all Phase 4 Data Mining pipelines (Methods B, C, D, E) and export results JSON.

Usage:
  .\\.venv\\Scripts\\python.exe analytics\\run_phase4_analytics.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ANALYTICS_ROOT = Path(__file__).resolve().parent
for sub in ("clustering", "association", "anomaly-detection", "forecasting"):
    path_str = str(ANALYTICS_ROOT / sub)
    if path_str not in sys.path:
        sys.path.insert(0, path_str)
if str(ANALYTICS_ROOT) not in sys.path:
    sys.path.insert(0, str(ANALYTICS_ROOT))

from basket_rules import run_basket_association  # noqa: E402
from common import DEFAULT_OUTPUT_JSON, load_clean_dataco  # noqa: E402
from customer_clustering import run_customer_clustering  # noqa: E402
from demand_forecasting import run_demand_forecasting  # noqa: E402
from order_anomalies import run_anomaly_detection  # noqa: E402


def main() -> None:
    print("[1/5] Loading & validating DataCo dataset via Phase 2 ETL pipeline...")
    df, checksum = load_clean_dataco()
    print(f"      Loaded {len(df):,} clean line-item rows (SHA-256: {checksum[:16]}...)")

    print("[2/5] Running Method C: Customer RFM + Logistics Clustering...")
    clustering = run_customer_clustering(df)
    print(
        f"      Selected k={clustering['selected_k']} | "
        f"Silhouette={clustering['selected_silhouette']}"
    )

    print("[3/5] Running Method D: Basket Association Rules (FP-Growth)...")
    association = run_basket_association(df)
    print(
        f"      Category rules={len(association['category_level']['rules'])} | "
        f"Product rules={len(association['product_level']['rules'])}"
    )

    print("[4/5] Running Method B: Anomaly Detection (Isolation Forest + IQR)...")
    anomalies = run_anomaly_detection(df)
    print(
        f"      Flagged={anomalies['iforest_anomaly_count']:,} "
        f"({anomalies['iforest_anomaly_rate_pct']}%) | "
        f"IQR-2+ overlap={anomalies['overlap_with_iqr_multi']:,}"
    )

    print("[5/5] Running Method E: Monthly Demand Forecasting...")
    forecasting = run_demand_forecasting(df)
    s_hw = forecasting["sales_forecast"]["models"]["holt_winters"]
    s_sn = forecasting["sales_forecast"]["models"]["seasonal_naive"]
    print(
        f"      Sales MAPE: Holt-Winters={s_hw['mape_pct']}% vs "
        f"Seasonal Naive={s_sn['mape_pct']}%"
    )

    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_id": "dataco_smart_supply_chain",
        "source_sha256": checksum,
        "rows_analyzed": int(len(df)),
        "clustering": clustering,
        "association": association,
        "anomalies": anomalies,
        "forecasting": forecasting,
    }

    DEFAULT_OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_OUTPUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    size_kb = DEFAULT_OUTPUT_JSON.stat().st_size / 1024.0
    print(f"[DONE] Saved Phase 4 artifact to {DEFAULT_OUTPUT_JSON} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()

"""CLI entry point for the repeatable DataCo Smart Supply Chain ETL pipeline.

Usage:
  # Local dry run (extract + transform + validate, no database writes):
  .\\.venv\\Scripts\\python.exe data-engineering\\run_dataco_etl.py --dry-run

  # Full load into Neon PostgreSQL:
  .\\.venv\\Scripts\\python.exe data-engineering\\run_dataco_etl.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow clean imports from hyphenated `data-engineering/` subdirectories
ETL_ROOT = Path(__file__).resolve().parent
for sub in ("ingestion", "transformations", "validation", "warehouse"):
    sys.path.insert(0, str(ETL_ROOT / sub))

from extract_dataco import DEFAULT_RAW_CSV, extract_dataco  # noqa: E402
from load_dataco import load_dataco_to_postgres  # noqa: E402
from transform_dataco import (  # noqa: E402
    build_dim_customer,
    build_dim_date,
    build_dim_geography,
    build_dim_product,
    transform_dataco,
)
from validate_dataco import validate_dataco  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the DataCo Smart Supply Chain ETL pipeline.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_RAW_CSV, help="Path to raw DataCo CSV.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run extract, transform, and validate without writing to PostgreSQL.",
    )
    args = parser.parse_args()

    print(f"[1/4] Extracting {args.csv} ...")
    raw_df, checksum = extract_dataco(args.csv)
    rows_read = len(raw_df)
    print(f"      Read {rows_read:,} rows | SHA-256: {checksum[:16]}...")

    print("[2/4] Transforming (dropping PII/null/duplicate alias cols, trimming strings) ...")
    transformed_df = transform_dataco(raw_df)

    print("[3/4] Validating rows ...")
    valid_df, rejected_df = validate_dataco(transformed_df)
    print(f"      Valid: {len(valid_df):,} | Rejected: {len(rejected_df):,}")
    if not rejected_df.empty:
        counts = rejected_df["reason_code"].value_counts().to_dict()
        print(f"      Rejection breakdown: {counts}")

    dim_date = build_dim_date(valid_df)
    dim_product = build_dim_product(valid_df)
    dim_customer = build_dim_customer(valid_df)
    dim_geography = build_dim_geography(valid_df)
    print(
        f"      Dimensions ready — date={len(dim_date):,}, product={len(dim_product):,}, "
        f"customer={len(dim_customer):,}, geography={len(dim_geography):,}"
    )

    if args.dry_run:
        print("[4/4] Dry run complete — no database writes performed.")
        return

    print("[4/4] Loading into Neon PostgreSQL (idempotent COPY) ...")
    summary = load_dataco_to_postgres(
        valid_df=valid_df,
        rejected_df=rejected_df,
        dim_date=dim_date,
        dim_product=dim_product,
        dim_customer=dim_customer,
        dim_geography=dim_geography,
        rows_read=rows_read,
        raw_object_key=f"local:{args.csv.as_posix()}",
    )
    print(
        f"[OK] ETL run_id={summary['run_id']} | read={summary['rows_read']:,} | "
        f"newly_loaded={summary['rows_loaded']:,} | rejected={summary['rows_rejected']:,}"
    )


if __name__ == "__main__":
    main()

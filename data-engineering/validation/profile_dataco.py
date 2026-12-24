"""Phase 0 Data Audit & Profiling Script for DataCo Smart Supply Chain.

Inspects raw CSV files in data/raw/dataco/ without modifying them, and prints
a structured summary (plus optionally saves JSON) covering checksums, encoding,
schema, missingness, duplicates, candidate grain/keys, date ranges, PII fields,
and data-quality anomalies.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw/dataco")
MAIN_CSV = RAW_DIR / "DataCoSupplyChainDataset.csv"
DESC_CSV = RAW_DIR / "DescriptionDataCoSupplyChain.csv"

PII_KEYWORDS = (
    "email",
    "password",
    "fname",
    "lname",
    "street",
    "name",
    "zipcode",
    "zip",
    "latitude",
    "longitude",
)

CATEGORICAL_COLS = [
    "Type",
    "Delivery Status",
    "Shipping Mode",
    "Order Status",
    "Market",
    "Order Region",
    "Department Name",
    "Customer Segment",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def detect_encoding(path: Path) -> str:
    for enc in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            with path.open("r", encoding=enc) as f:
                f.read()
            return enc
        except UnicodeDecodeError:
            continue
    return "latin-1"


def main() -> None:
    if not MAIN_CSV.exists():
        raise FileNotFoundError(f"Missing {MAIN_CSV}")

    main_enc = detect_encoding(MAIN_CSV)
    desc_enc = detect_encoding(DESC_CSV) if DESC_CSV.exists() else None

    print("=== FILE METADATA ===")
    for p, enc in [(MAIN_CSV, main_enc), (DESC_CSV, desc_enc)]:
        if p.exists():
            print(f"File: {p.name}")
            print(f"  Size (bytes): {p.stat().st_size:,}")
            print(f"  Encoding: {enc}")
            print(f"  SHA-256: {sha256_file(p)}")

    print("\n=== DESCRIPTION FILE ===")
    if DESC_CSV.exists():
        desc_df = pd.read_csv(DESC_CSV, encoding=desc_enc)
        print(f"Shape: {desc_df.shape}")
        print(desc_df.to_string(index=False))

    print("\n=== MAIN DATASET ===")
    df = pd.read_csv(MAIN_CSV, encoding=main_enc, low_memory=False)
    print(f"Rows: {len(df):,} | Columns: {df.shape[1]}")
    print(f"Exact duplicate rows: {df.duplicated().sum():,}")

    print("\n=== SCHEMA & NULLS ===")
    for col in df.columns:
        nulls = int(df[col].isna().sum())
        pct = nulls / len(df) * 100
        nunique = int(df[col].nunique(dropna=True))
        print(f"  {col!r:42s} dtype={str(df[col].dtype):10s} nulls={nulls:6d} ({pct:5.2f}%) nunique={nunique:,}")

    print("\n=== CANDIDATE GRAIN / KEYS ===")
    for key in ["Order Item Id", "Order Id", "Product Card Id", "Customer Id", "Category Id", "Department Id"]:
        if key in df.columns:
            nunique = int(df[key].nunique(dropna=True))
            is_unique = nunique == len(df)
            print(f"  {key:20s}: {nunique:8,d} unique | unique_per_row={is_unique}")
    if {"Order Id", "Order Item Cardprod Id"}.issubset(df.columns):
        dups = df.duplicated(subset=["Order Id", "Order Item Cardprod Id"]).sum()
        print(f"  (Order Id, Order Item Cardprod Id) duplicates: {dups:,}")

    print("\n=== DATE RANGES ===")
    for dcol in ["order date (DateOrders)", "shipping date (DateOrders)"]:
        if dcol in df.columns:
            parsed = pd.to_datetime(df[dcol], errors="coerce")
            invalid = int(parsed.isna().sum())
            print(f"  {dcol}: min={parsed.min()} | max={parsed.max()} | unparseable={invalid}")
    if {"order date (DateOrders)", "shipping date (DateOrders)"}.issubset(df.columns):
        od = pd.to_datetime(df["order date (DateOrders)"], errors="coerce")
        sd = pd.to_datetime(df["shipping date (DateOrders)"], errors="coerce")
        ship_before_order = int((sd < od).sum())
        print(f"  Rows where shipping_date < order_date: {ship_before_order:,}")

    print("\n=== CATEGORICAL DISTRIBUTIONS ===")
    for col in CATEGORICAL_COLS:
        if col in df.columns:
            vc = df[col].value_counts(dropna=False).head(10).to_dict()
            print(f"  {col} ({df[col].nunique()} unique): {json.dumps(vc, ensure_ascii=False)}")

    print("\n=== TARGET & DELIVERY CHECKS ===")
    if "Late_delivery_risk" in df.columns:
        print(f"  Late_delivery_risk counts: {df['Late_delivery_risk'].value_counts(dropna=False).to_dict()}")
    if {"Days for shipping (real)", "Days for shipment (scheduled)", "Late_delivery_risk"}.issubset(df.columns):
        diff = df["Days for shipping (real)"] - df["Days for shipment (scheduled)"]
        print(f"  real - scheduled days: min={diff.min()}, median={diff.median()}, max={diff.max()}")
        derived_late = (diff > 0).astype(int)
        mismatch = int((derived_late != df["Late_delivery_risk"]).sum())
        print(f"  Mismatch between (real > scheduled) and Late_delivery_risk: {mismatch:,}")
        if mismatch > 0:
            ct = pd.crosstab(df["Delivery Status"], df["Late_delivery_risk"])
            print("  Delivery Status vs Late_delivery_risk:")
            print(ct.to_string())

    print("\n=== NUMERIC SANITY CHECKS ===")
    check_cols = [
        "Sales",
        "Order Item Total",
        "Order Profit Per Order",
        "Benefit per order",
        "Order Item Discount",
        "Order Item Discount Rate",
        "Order Item Quantity",
        "Order Item Product Price",
        "Days for shipping (real)",
        "Days for shipment (scheduled)",
    ]
    for col in check_cols:
        if col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce")
            neg = int((s < 0).sum())
            zero = int((s == 0).sum())
            print(
                f"  {col:32s}: min={s.min():10.2f} median={s.median():10.2f} "
                f"max={s.max():10.2f} neg={neg:6d} zero={zero:6d}"
            )

    print("\n=== POTENTIAL PII / SENSITIVE COLUMNS ===")
    flagged = [c for c in df.columns if any(k in c.lower() for k in PII_KEYWORDS)]
    for c in flagged:
        sample = df[c].dropna().astype(str).head(2).tolist()
        print(f"  {c!r:30s} nunique={df[c].nunique(dropna=True):,} sample={sample}")

    print("\n=== REDUNDANT COLUMN CHECKS ===")
    pairs = [
        ("Sales per customer", "Order Item Total"),
        ("Benefit per order", "Order Profit Per Order"),
        ("Product Price", "Order Item Product Price"),
        ("Product Card Id", "Order Item Cardprod Id"),
        ("Category Id", "Product Category Id"),
        ("Customer Id", "Order Customer Id"),
        ("Order Item Discount", "Order Item Discount Rate"),
    ]
    for a, b in pairs:
        if a in df.columns and b in df.columns:
            if pd.api.types.is_numeric_dtype(df[a]) and pd.api.types.is_numeric_dtype(df[b]):
                eq = int((df[a].round(4) == df[b].round(4)).sum())
            else:
                eq = int((df[a].astype(str) == df[b].astype(str)).sum())
            print(f"  {a} == {b}: {eq:,}/{len(df):,} rows ({eq/len(df)*100:.2f}%)")


if __name__ == "__main__":
    main()

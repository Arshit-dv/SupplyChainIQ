"""Extraction step for DataCo Smart Supply Chain CSV."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

DEFAULT_RAW_CSV = Path("data/raw/dataco/DataCoSupplyChainDataset.csv")
SOURCE_ID = "dataco_smart_supply_chain"
EXPECTED_ENCODING = "cp1252"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_dataco(csv_path: Path = DEFAULT_RAW_CSV) -> tuple[pd.DataFrame, str]:
    """Read raw DataCo CSV using verified cp1252 encoding and return (df, sha256)."""
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Raw DataCo CSV not found at {csv_path}. "
            "Download it from https://doi.org/10.17632/8gx2fvg2k6 and place it in data/raw/dataco/."
        )
    checksum = sha256_file(csv_path)
    df = pd.read_csv(csv_path, encoding=EXPECTED_ENCODING, low_memory=False)
    df["_source_row_num"] = range(1, len(df) + 1)
    return df, checksum

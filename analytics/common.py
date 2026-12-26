"""Shared data loader for Phase 4 analytics modules.

Reuses the Phase 2 ETL extract/transform/validate pipeline so all offline
data mining runs on the exact same cleaned 180,519-row dataset as Neon.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
ETL_ROOT = REPO_ROOT / "data-engineering"
DEFAULT_OUTPUT_JSON = REPO_ROOT / "backend" / "app" / "analytics" / "phase4_results.json"


def _ensure_etl_paths() -> None:
    for sub in ("ingestion", "transformations", "validation"):
        path_str = str(ETL_ROOT / sub)
        if path_str not in sys.path:
            sys.path.insert(0, path_str)


def load_clean_dataco(csv_path: Path | None = None) -> tuple[pd.DataFrame, str]:
    """Extract, transform, and validate DataCo CSV into the canonical DataFrame."""
    _ensure_etl_paths()
    from extract_dataco import DEFAULT_RAW_CSV, extract_dataco
    from transform_dataco import transform_dataco
    from validate_dataco import validate_dataco

    target = csv_path or DEFAULT_RAW_CSV
    raw_df, checksum = extract_dataco(target)
    transformed_df = transform_dataco(raw_df)
    valid_df, _rejected_df = validate_dataco(transformed_df)
    return valid_df, checksum

"""Lightweight loader for precomputed Phase 4 data mining results."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

ARTIFACT_PATH = Path(__file__).resolve().parent / "phase4_results.json"


@lru_cache(maxsize=1)
def get_phase4_results() -> dict[str, Any]:
    """Load precomputed Phase 4 clustering, association, anomaly, and forecast results."""
    if not ARTIFACT_PATH.exists():
        raise FileNotFoundError(
            f"Phase 4 analytics artifact not found at {ARTIFACT_PATH}. "
            "Run `python analytics/run_phase4_analytics.py` first."
        )
    return json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))

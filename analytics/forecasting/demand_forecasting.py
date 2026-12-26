"""Method E: Monthly Demand & Sales Forecasting (Time-Aware Split).

Aggregates DataCo order line items to monthly time series, drops incomplete
trailing months if partial, splits strictly chronologically (no random shuffle),
and compares Holt-Winters Exponential Smoothing against Seasonal Naive & Moving Average.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing


def _metrics(actual: np.ndarray, pred: np.ndarray) -> dict[str, float]:
    err = actual - pred
    mae = float(np.mean(np.abs(err)))
    rmse = float(np.sqrt(np.mean(err**2)))
    denom = np.where(np.abs(actual) < 1e-9, np.nan, np.abs(actual))
    mape = float(np.nanmean(np.abs(err) / denom) * 100.0)
    return {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape_pct": round(mape, 2),
    }


def _forecast_series(series: pd.Series, holdout_months: int = 6) -> dict[str, Any]:
    """Fit Seasonal Naive, 3-Month Moving Avg, and Holt-Winters on chronological split."""
    if len(series) < holdout_months + 12:
        holdout_months = max(3, len(series) // 5)

    train = series.iloc[:-holdout_months]
    test = series.iloc[-holdout_months:]
    actual = test.values.astype(float)

    # Baseline 1: Seasonal Naive (value from 12 months earlier)
    seasonal_naive_pred = np.array([train.iloc[-12 + (i % 12)] for i in range(len(test))], dtype=float)

    # Baseline 2: 3-Month Trailing Moving Average (static forecast from train tail)
    ma3_val = float(train.iloc[-3:].mean())
    ma3_pred = np.full(len(test), ma3_val, dtype=float)

    # Model: Holt-Winters Exponential Smoothing (additive trend + additive seasonality)
    if len(train) >= 24:
        hw_fit = ExponentialSmoothing(
            train,
            trend="add",
            seasonal="add",
            seasonal_periods=12,
            initialization_method="estimated",
        ).fit(optimized=True)
    else:
        hw_fit = ExponentialSmoothing(
            train,
            trend="add",
            seasonal=None,
            initialization_method="estimated",
        ).fit(optimized=True)
    hw_pred = np.maximum(0.0, hw_fit.forecast(len(test)).values.astype(float))

    hw_metrics = _metrics(actual, hw_pred)
    sn_metrics = _metrics(actual, seasonal_naive_pred)
    ma_metrics = _metrics(actual, ma3_pred)

    timeline: list[dict[str, Any]] = []
    for idx, val in train.items():
        timeline.append(
            {
                "month": idx.strftime("%Y-%m"),
                "split": "train",
                "actual": round(float(val), 2),
                "holt_winters": None,
                "seasonal_naive": None,
            }
        )
    for i, (idx, val) in enumerate(test.items()):
        timeline.append(
            {
                "month": idx.strftime("%Y-%m"),
                "split": "test",
                "actual": round(float(val), 2),
                "holt_winters": round(float(hw_pred[i]), 2),
                "seasonal_naive": round(float(seasonal_naive_pred[i]), 2),
            }
        )

    return {
        "train_months": int(len(train)),
        "test_months": int(len(test)),
        "train_range": f"{train.index[0].strftime('%Y-%m')} to {train.index[-1].strftime('%Y-%m')}",
        "test_range": f"{test.index[0].strftime('%Y-%m')} to {test.index[-1].strftime('%Y-%m')}",
        "models": {
            "holt_winters": hw_metrics,
            "seasonal_naive": sn_metrics,
            "moving_avg_3m": ma_metrics,
        },
        "series": timeline,
    }


def run_demand_forecasting(df: pd.DataFrame, holdout_months: int = 6) -> dict[str, Any]:
    """Run chronological monthly forecasting for both sales and unique order volume."""
    work = df.copy()
    work["order_ts"] = pd.to_datetime(work["order_ts"])
    work["order_month"] = work["order_ts"].dt.to_period("M").dt.to_timestamp()

    monthly = (
        work.groupby("order_month", as_index=True)
        .agg(
            monthly_sales=("sales", "sum"),
            monthly_orders=("order_id", "nunique"),
            days_present=("order_ts", lambda s: s.dt.day.nunique()),
        )
        .sort_index()
    )

    # Drop partial trailing/leading months (fewer than 20 active days) to avoid artificial cliff artifacts
    dropped_months = [
        idx.strftime("%Y-%m")
        for idx, row in monthly.iterrows()
        if row["days_present"] < 20
    ]
    complete = monthly[monthly["days_present"] >= 20].copy()
    complete = complete.asfreq("MS").ffill()

    sales_fc = _forecast_series(complete["monthly_sales"], holdout_months=holdout_months)
    orders_fc = _forecast_series(complete["monthly_orders"], holdout_months=holdout_months)

    return {
        "method": "Holt-Winters Exponential Smoothing vs Seasonal Naive",
        "grain": "monthly (YYYY-MM)",
        "complete_months": int(len(complete)),
        "dropped_partial_months": dropped_months,
        "sales_forecast": sales_fc,
        "orders_forecast": orders_fc,
        "notes": (
            "Strict chronological holdout split (never randomly shuffled). "
            "DataCo sales are steady (~$1.0M-$1.1M/mo) through 2017-10 before a dataset wind-down in 2017-11..2018-01, "
            "which drives elevated holdout MAPE for all time-series models."
        ),
    }

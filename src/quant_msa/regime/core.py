"""Past-only corrected CSI300 market-regime model."""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd


def calculate_rsi(close: pd.Series, window: int = 14) -> pd.Series:
    """Return simple rolling RSI with deterministic flat/up/down edge behavior."""
    values = close.astype(float)
    delta = values.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window, min_periods=window).mean()
    avg_loss = loss.rolling(window, min_periods=window).mean()
    denominator = avg_gain + avg_loss
    rsi = 100 * avg_gain / denominator
    rsi = rsi.mask((avg_loss == 0) & (avg_gain > 0), 100.0)
    rsi = rsi.mask((avg_gain == 0) & (avg_loss > 0), 0.0)
    rsi = rsi.mask((avg_gain == 0) & (avg_loss == 0), 50.0)
    return rsi


def rolling_zscore(
    series: pd.Series, window: int = 252, min_periods: int = 60
) -> pd.Series:
    """Normalize each observation only with its trailing window ending at that row."""
    mean = series.rolling(window, min_periods=min_periods).mean()
    std = series.rolling(window, min_periods=min_periods).std(ddof=0)
    result = (series - mean) / std.where(std > 1e-12)
    return result.mask(std <= 1e-12, 0.0)


def _classify_past_quantiles(composite: pd.Series, min_history: int = 60) -> pd.Series:
    """Map scores to five states using quantiles from strictly earlier rows."""
    history = composite.shift(1).expanding(min_periods=min_history)
    q10 = history.quantile(0.10)
    q30 = history.quantile(0.30)
    q70 = history.quantile(0.70)
    q90 = history.quantile(0.90)

    fallback = pd.Series(
        np.select(
            [composite <= -1.0, composite <= -0.25, composite < 0.25, composite < 1.0],
            [-2, -1, 0, 1],
            default=2,
        ),
        index=composite.index,
        dtype="int64",
    )
    ready = q10.notna() & q30.notna() & q70.notna() & q90.notna()
    classified = pd.Series(
        np.select(
            [composite <= q10, composite <= q30, composite < q70, composite < q90],
            [-2, -1, 0, 1],
            default=2,
        ),
        index=composite.index,
        dtype="int64",
    )
    return classified.where(ready, fallback).astype(int)


def compute_regime_history(
    benchmark: pd.DataFrame,
    as_of: date,
    *,
    volatility_window: int = 20,
    volume_short_window: int = 5,
    volume_long_window: int = 20,
    rsi_window: int = 14,
    normalization_window: int = 252,
    min_normalization_history: int = 60,
) -> pd.DataFrame:
    """Compute a transparent past-only five-state regime history."""
    frame = benchmark.copy()
    frame["date"] = pd.to_datetime(frame["date"])
    frame = frame.loc[frame["date"].dt.date <= as_of].sort_values("date", kind="stable")
    frame = frame.drop_duplicates("date", keep="last").set_index("date")
    returns = frame["close"].astype(float).pct_change(fill_method=None)
    frame["vol_raw"] = returns.rolling(
        volatility_window, min_periods=volatility_window
    ).std(ddof=1)
    short_volume = frame["volume"].astype(float).rolling(
        volume_short_window, min_periods=volume_short_window
    ).mean()
    long_volume = frame["volume"].astype(float).rolling(
        volume_long_window, min_periods=volume_long_window
    ).mean()
    frame["volume_raw"] = short_volume / long_volume.replace(0, np.nan) - 1
    frame["rsi_raw"] = calculate_rsi(frame["close"], rsi_window)
    frame["vol_norm"] = rolling_zscore(
        frame["vol_raw"], normalization_window, min_normalization_history
    )
    frame["volume_norm"] = rolling_zscore(
        frame["volume_raw"], normalization_window, min_normalization_history
    )
    frame["rsi_norm"] = rolling_zscore(
        frame["rsi_raw"], normalization_window, min_normalization_history
    )
    frame["composite_score"] = (
        -0.40 * frame["vol_norm"]
        + 0.30 * frame["volume_norm"]
        + 0.30 * frame["rsi_norm"]
    )
    valid = frame.dropna(subset=["composite_score"]).copy()
    valid["state"] = _classify_past_quantiles(valid["composite_score"])
    return valid[
        [
            "vol_raw",
            "volume_raw",
            "rsi_raw",
            "vol_norm",
            "volume_norm",
            "rsi_norm",
            "composite_score",
            "state",
        ]
    ]

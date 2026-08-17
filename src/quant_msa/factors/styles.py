"""Pure Smart Beta style calculations and explicit legacy fallbacks."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

from quant_msa.factors.legacy_pools import load_legacy_style_pools


@dataclass(frozen=True)
class StylePoolResult:
    pools: dict[str, list[str]]
    scores: pd.DataFrame
    sources: dict[str, str]


def quality_scores(fundamentals: pd.DataFrame) -> pd.DataFrame:
    """Corrected legacy quality screen; higher gross margin is better.

    Unlike the legacy notebook, gross margin uses revenue as the denominator:
    ``(revenue - cost) / revenue``.
    """
    frame = fundamentals.copy()
    revenue = frame["revenue"].replace(0, np.nan)
    equity = frame["equity"].replace(0, np.nan)
    frame["gross_margin"] = (frame["revenue"] - frame["cost"]) / revenue
    frame["net_margin"] = frame["net_profit"] / revenue
    frame["roe"] = frame["net_profit"] / equity
    eligible = frame.loc[
        (frame[["net_profit", "revenue", "cost", "equity"]] > 1e8).all(axis=1)
        & (frame["net_margin"] > 0.10)
        & (frame["gross_margin"] > 0.30)
        & (frame["roe"] > 0.10)
    ].copy()
    eligible["score"] = eligible["gross_margin"]
    return eligible.sort_values(["score", "symbol"], ascending=[False, True])


def value_scores(valuations: pd.DataFrame) -> pd.DataFrame:
    """Combine PB/PE/PS/PCF so higher corrected score always means cheaper."""
    frame = valuations.copy()
    columns = ["pb", "pe", "ps", "pcf"]
    frame = frame.loc[(frame[columns] > 0).all(axis=1)].copy()
    z_columns: list[str] = []
    for column in columns:
        std = frame[column].std(ddof=1)
        z_name = f"z_{column}"
        frame[z_name] = 0.0 if not np.isfinite(std) or std == 0 else (
            frame[column] - frame[column].mean()
        ) / std
        z_columns.append(z_name)
    frame["score"] = -frame[z_columns].sum(axis=1)
    return frame.sort_values(["score", "symbol"], ascending=[False, True])


def dividend_scores(dividends: pd.DataFrame) -> pd.DataFrame:
    frame = dividends.loc[dividends["dividend_yield_ttm"] > 0].copy()
    frame["score"] = frame["dividend_yield_ttm"]
    return frame.sort_values(["score", "symbol"], ascending=[False, True])


def _as_of_prices(prices: pd.DataFrame, as_of: date) -> pd.DataFrame:
    frame = prices.copy()
    frame["date"] = pd.to_datetime(frame["date"])
    return frame.loc[frame["date"].dt.date <= as_of].sort_values(
        ["symbol", "date"], kind="stable"
    )


def momentum_scores(prices: pd.DataFrame, as_of: date, lookback: int = 20) -> pd.DataFrame:
    """Compute trailing trading-day momentum using no row after ``as_of``."""
    rows: list[dict[str, object]] = []
    for symbol, group in _as_of_prices(prices, as_of).groupby("symbol", sort=True):
        group = group.dropna(subset=["close"])
        if len(group) < lookback + 1 or group.iloc[-1]["date"].date() != as_of:
            continue
        window = group.tail(lookback + 1)
        first = float(window.iloc[0]["close"])
        if first <= 0:
            continue
        rows.append({"symbol": symbol, "score": float(window.iloc[-1]["close"]) / first - 1})
    return pd.DataFrame(rows, columns=["symbol", "score"]).sort_values(
        ["score", "symbol"], ascending=[False, True], kind="stable"
    )


def low_volatility_scores(
    prices: pd.DataFrame, as_of: date, lookback: int = 60
) -> pd.DataFrame:
    """Transparent corrected proxy: negative trailing daily-return volatility."""
    rows: list[dict[str, object]] = []
    for symbol, group in _as_of_prices(prices, as_of).groupby("symbol", sort=True):
        group = group.dropna(subset=["close"])
        if len(group) < lookback + 1 or group.iloc[-1]["date"].date() != as_of:
            continue
        returns = group.tail(lookback + 1)["close"].pct_change().dropna()
        volatility = float(returns.std(ddof=1))
        if np.isfinite(volatility):
            rows.append({"symbol": symbol, "score": -volatility})
    return pd.DataFrame(rows, columns=["symbol", "score"]).sort_values(
        ["score", "symbol"], ascending=[False, True], kind="stable"
    )


def build_hybrid_style_pools(
    prices: pd.DataFrame,
    universe: list[str],
    as_of: date,
    pool_size: int = 50,
) -> StylePoolResult:
    """Build current price styles and explicit slow-factor legacy fallbacks."""
    universe_set = set(universe)
    legacy = load_legacy_style_pools()
    momentum = momentum_scores(prices, as_of).head(pool_size)
    low_vol = low_volatility_scores(prices, as_of).head(pool_size)
    if len(momentum) < pool_size or len(low_vol) < pool_size:
        raise RuntimeError(
            f"insufficient current price-style coverage: momentum={len(momentum)}, "
            f"low_volatility={len(low_vol)}"
        )

    pools = {
        "quality": [s for s in legacy["quality"] if s in universe_set][:pool_size],
        "value": [s for s in legacy["value"] if s in universe_set][:pool_size],
        "dividend": [s for s in legacy["dividend"] if s in universe_set][:pool_size],
        "momentum": momentum["symbol"].tolist(),
        "low_volatility": low_vol["symbol"].tolist(),
    }
    scores = pd.concat(
        [
            momentum.assign(style="momentum"),
            low_vol.assign(style="low_volatility"),
        ],
        ignore_index=True,
    )
    sources = {
        "quality": "legacy_rank_current_universe_fallback",
        "value": "legacy_rank_current_universe_fallback",
        "dividend": "legacy_rank_current_universe_fallback",
        "momentum": "current_20_trading_day_return",
        "low_volatility": "current_60_day_return_volatility_proxy",
    }
    return StylePoolResult(pools=pools, scores=scores, sources=sources)

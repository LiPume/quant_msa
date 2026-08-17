"""Pure SI, EAI, STAI and MSA fusion calculations."""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd


def compute_excess_returns(
    prices: pd.DataFrame, benchmark: pd.DataFrame, as_of: date
) -> pd.DataFrame:
    """Return stock-minus-benchmark daily returns bounded by ``as_of``."""
    stock = prices.copy()
    stock["date"] = pd.to_datetime(stock["date"])
    stock = stock.loc[stock["date"].dt.date <= as_of]
    close = stock.pivot(index="date", columns="symbol", values="close").sort_index()
    stock_returns = close.pct_change(fill_method=None)

    bench = benchmark.copy()
    bench["date"] = pd.to_datetime(bench["date"])
    bench = bench.loc[bench["date"].dt.date <= as_of].drop_duplicates("date")
    benchmark_returns = bench.set_index("date")["close"].sort_index().pct_change(
        fill_method=None
    )
    return stock_returns.sub(benchmark_returns, axis=0).dropna(how="all")


def compute_si(
    excess: pd.DataFrame,
    regimes: pd.Series,
    *,
    min_regimes: int,
    min_regime_observations: int,
    epsilon: float,
) -> pd.Series:
    values: dict[str, float] = {}
    aligned_regimes = regimes.reindex(excess.index)
    for symbol in excess.columns:
        frame = pd.DataFrame({"excess": excess[symbol], "regime": aligned_regimes}).dropna()
        means = frame.groupby("regime")["excess"].agg(["mean", "count"])
        means = means.loc[means["count"] >= min_regime_observations, "mean"]
        if len(means) >= min_regimes:
            dispersion = float(means.std(ddof=0))
            values[symbol] = 1.0 / max(dispersion, epsilon)
    return pd.Series(values, name="si", dtype=float)


def compute_eai(
    excess: pd.DataFrame,
    regimes: pd.Series,
    current_regime: int,
    *,
    min_observations: int,
) -> pd.Series:
    matching_dates = regimes.index[regimes == current_regime]
    values = excess.reindex(matching_dates).mean(axis=0, skipna=True)
    counts = excess.reindex(matching_dates).count(axis=0)
    return values.where(counts >= min_observations).rename("eai")


def compute_stai(
    excess: pd.DataFrame,
    regimes: pd.Series,
    as_of: date,
    *,
    post_window: int,
    min_transitions: int,
) -> pd.Series:
    transitions = regimes.ne(regimes.shift(1)) & regimes.shift(1).notna()
    transition_dates = regimes.index[transitions]
    completed_windows: list[pd.Series] = []
    for transition_date in transition_dates:
        future = excess.loc[excess.index > transition_date].head(post_window)
        if len(future) != post_window or future.index[-1].date() >= as_of:
            continue
        completed_windows.append(future.mean(axis=0, skipna=True))
    if len(completed_windows) < min_transitions:
        return pd.Series(index=excess.columns, name="stai", dtype=float)
    window_frame = pd.DataFrame(completed_windows)
    counts = window_frame.count(axis=0)
    return window_frame.mean(axis=0, skipna=True).where(counts >= min_transitions).rename("stai")


def robust_percentile(series: pd.Series) -> pd.Series:
    """Cross-sectional percentile score with neutral handling for constants."""
    result = pd.Series(np.nan, index=series.index, dtype=float)
    valid = series.dropna()
    if valid.empty:
        return result
    if valid.nunique(dropna=True) <= 1:
        result.loc[valid.index] = 0.5
    else:
        result.loc[valid.index] = valid.rank(method="average", pct=True)
    return result


def select_msa_weights(regimes: pd.Series) -> tuple[str, dict[str, float]]:
    current = int(regimes.iloc[-1])
    previous = int(regimes.iloc[-2]) if len(regimes) >= 2 else current
    if current != previous:
        return "transition", {"si": 0.2, "eai": 0.3, "stai": 0.5}
    if abs(current) == 2 and len(regimes) >= 5 and regimes.tail(5).eq(current).all():
        return "stable_extreme", {"si": 0.2, "eai": 0.6, "stai": 0.2}
    return "default", {"si": 0.4, "eai": 0.3, "stai": 0.3}


def compute_msa_scores(
    excess_returns: pd.DataFrame,
    regime_states: pd.Series,
    candidates: list[str],
    as_of: date,
    *,
    post_window: int = 5,
    min_regimes: int = 2,
    min_regime_observations: int = 5,
    min_eai_observations: int = 5,
    min_transitions: int = 2,
    epsilon: float = 1e-6,
) -> tuple[pd.DataFrame, str, dict[str, float]]:
    """Compute MSA from strictly pre-``as_of`` historical outcomes."""
    regimes = regime_states.copy()
    regimes.index = pd.to_datetime(regimes.index)
    regimes = regimes.loc[regimes.index.date <= as_of].dropna().astype(int)
    if regimes.empty or regimes.index[-1].date() != as_of:
        raise ValueError("regime history must contain the requested as_of date")
    columns = [symbol for symbol in candidates if symbol in excess_returns.columns]
    historical = excess_returns.loc[excess_returns.index.date < as_of, columns]
    historical_regimes = regimes.loc[regimes.index.date < as_of]
    current_regime = int(regimes.iloc[-1])

    components = pd.DataFrame(index=pd.Index(candidates, name="symbol"))
    components["si"] = compute_si(
        historical,
        historical_regimes,
        min_regimes=min_regimes,
        min_regime_observations=min_regime_observations,
        epsilon=epsilon,
    )
    components["eai"] = compute_eai(
        historical,
        historical_regimes,
        current_regime,
        min_observations=min_eai_observations,
    )
    components["stai"] = compute_stai(
        historical,
        historical_regimes,
        as_of,
        post_window=post_window,
        min_transitions=min_transitions,
    )
    for name in ("si", "eai", "stai"):
        components[f"{name}_norm"] = robust_percentile(components[name])

    regime_phase, base_weights = select_msa_weights(regimes)
    scores: list[float] = []
    confidences: list[float] = []
    for _, row in components.iterrows():
        available = [name for name in base_weights if pd.notna(row[f"{name}_norm"])]
        if not available:
            scores.append(np.nan)
            confidences.append(0.0)
            continue
        total_weight = sum(base_weights[name] for name in available)
        score = sum(
            base_weights[name] / total_weight * float(row[f"{name}_norm"])
            for name in available
        )
        scores.append(score)
        confidences.append(len(available) / 3)
    components["msa_score"] = scores
    components["confidence"] = confidences
    return components.reset_index(), regime_phase, base_weights

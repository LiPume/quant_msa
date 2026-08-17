"""End-to-end local stock-selection pipeline; never submits orders."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
import yaml

from quant_msa.data.akshare_provider import AkshareSinaProvider
from quant_msa.data.base import MarketDataProvider
from quant_msa.factors.styles import build_hybrid_style_pools
from quant_msa.msa.core import compute_excess_returns, compute_msa_scores
from quant_msa.portfolio.routing import route_candidates
from quant_msa.regime.core import compute_regime_history


@dataclass(frozen=True)
class PipelineResult:
    as_of: date
    regime: int
    regime_phase: str
    first_round_count: int
    targets: pd.DataFrame
    output_path: Path | None


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _load_config(path: Path | str | None = None) -> dict[str, Any]:
    config_path = Path(path) if path is not None else _repo_root() / "config" / "default.yaml"
    return yaml.safe_load(config_path.read_text(encoding="utf-8"))


def _parse_date(value: date | str | None) -> date | None:
    if value is None or isinstance(value, date):
        return value
    return date.fromisoformat(value)


def _latest_common_as_of(
    requested: date | None,
    universe_snapshot: date,
    benchmark: pd.DataFrame,
) -> date:
    benchmark_latest = pd.to_datetime(benchmark["date"]).max().date()
    upper_bound = requested or datetime.now(ZoneInfo("Asia/Shanghai")).date()
    effective = min(upper_bound, universe_snapshot, benchmark_latest)
    if effective < universe_snapshot:
        raise RuntimeError(
            "benchmark/requested date predates the only available CSI300 membership snapshot; "
            f"snapshot={universe_snapshot}, benchmark_latest={benchmark_latest}, requested={requested}"
        )
    return effective


def _target_weights(count: int, cash_buffer: float) -> list[float]:
    if count <= 0:
        return []
    per_stock = (1.0 - cash_buffer) / count
    weights = [round(per_stock, 10)] * count
    excess = sum(weights) - (1.0 - cash_buffer)
    if excess > 0:
        weights[-1] = round(weights[-1] - excess, 10)
    return weights


def run_research_pipeline(
    as_of: date | str | None = None,
    *,
    provider: MarketDataProvider | None = None,
    config_path: Path | str | None = None,
    output_path: Path | str | None = None,
    write_output: bool = True,
    refresh_data: bool = False,
) -> PipelineResult:
    """Generate corrected Top30 targets from cached/real data.

    Slow fundamental styles use the explicitly documented legacy-ranking fallback;
    momentum, low volatility, market regime, and all MSA components are recomputed
    from current real daily bars.
    """
    config = _load_config(config_path)
    requested = _parse_date(as_of)
    if provider is None:
        provider = AkshareSinaProvider(
            cache_dir=config["data"]["cache_dir"],
            refresh=refresh_data,
            max_workers=int(config["data"]["max_workers"]),
        )
    if not isinstance(provider, AkshareSinaProvider):
        raise TypeError("the current production pipeline requires AkshareSinaProvider")

    universe_frame = provider.get_universe_frame(requested)
    snapshot = provider.universe_as_of
    if snapshot is None:
        raise RuntimeError("provider did not expose a dated universe snapshot")
    provisional_end = requested or datetime.now(ZoneInfo("Asia/Shanghai")).date()
    history_days = int(config["data"]["history_calendar_days"])
    provisional_start = provisional_end - timedelta(days=history_days)
    benchmark = provider.get_benchmark_prices(provisional_start, provisional_end)
    if benchmark.empty:
        raise RuntimeError("benchmark history is empty")
    effective_as_of = _latest_common_as_of(requested, snapshot, benchmark)
    start = effective_as_of - timedelta(days=history_days)
    benchmark = benchmark.loc[
        (pd.to_datetime(benchmark["date"]).dt.date >= start)
        & (pd.to_datetime(benchmark["date"]).dt.date <= effective_as_of)
    ].copy()

    universe = universe_frame["symbol"].tolist()
    prices = provider.get_prices(universe, start, effective_as_of)
    latest_by_symbol = prices.groupby("symbol")["date"].max().dt.date
    eligible_universe = sorted(
        symbol for symbol in universe if latest_by_symbol.get(symbol) == effective_as_of
    )
    if len(eligible_universe) < 250:
        raise RuntimeError(
            f"only {len(eligible_universe)} CSI300 members have prices on {effective_as_of}"
        )
    prices = prices.loc[prices["symbol"].isin(eligible_universe)].copy()

    style_result = build_hybrid_style_pools(
        prices,
        eligible_universe,
        effective_as_of,
        pool_size=int(config["style_pools"]["pool_size"]),
    )
    regime_history = compute_regime_history(
        benchmark,
        effective_as_of,
        volatility_window=int(config["regime"]["volatility_window"]),
        volume_short_window=int(config["regime"]["volume_short_window"]),
        volume_long_window=int(config["regime"]["volume_long_window"]),
        rsi_window=int(config["regime"]["rsi_window"]),
        normalization_window=int(config["regime"]["normalization_window"]),
    )
    if regime_history.empty or regime_history.index[-1].date() != effective_as_of:
        raise RuntimeError(f"no valid market regime for {effective_as_of}")
    current_regime = int(regime_history.iloc[-1]["state"])
    candidates, memberships, _ = route_candidates(
        style_result.pools,
        current_regime,
        total=int(config["project"]["first_round_target_count"]),
    )
    candidates = [symbol for symbol in candidates if symbol in eligible_universe]
    if len(candidates) < int(config["project"]["target_count"]):
        raise RuntimeError(f"first-round candidate count is only {len(candidates)}")

    excess = compute_excess_returns(prices, benchmark, effective_as_of)
    msa, regime_phase, _ = compute_msa_scores(
        excess,
        regime_history["state"],
        candidates,
        effective_as_of,
        post_window=int(config["msa"]["transition_observation_window"]),
        min_regime_observations=int(config["msa"]["min_regime_observations"]),
        min_eai_observations=int(config["msa"]["min_eai_observations"]),
        min_transitions=int(config["msa"]["min_transitions"]),
    )
    ranked = msa.dropna(subset=["msa_score"]).sort_values(
        ["msa_score", "symbol"], ascending=[False, True], kind="stable"
    )
    target_count = int(config["project"]["target_count"])
    ranked = ranked.head(target_count).copy()
    if len(ranked) != target_count:
        raise RuntimeError(f"MSA produced {len(ranked)} valid targets, expected {target_count}")
    if ranked["symbol"].duplicated().any():
        raise RuntimeError("duplicate symbols survived final ranking")

    current_scores = style_result.scores.pivot(
        index="symbol", columns="style", values="score"
    ).rename(
        columns={
            "momentum": "momentum_score",
            "low_volatility": "low_vol_score",
        }
    )
    ranked = ranked.join(current_scores, on="symbol")
    ranked.insert(1, "rank", range(1, len(ranked) + 1))
    ranked["regime"] = current_regime
    ranked["regime_phase"] = regime_phase
    ranked["style_sources"] = ranked["symbol"].map(
        lambda symbol: ";".join(
            f"{style}({style_result.sources[style]})" for style in memberships[symbol]
        )
    )
    ranked["as_of_date"] = effective_as_of.isoformat()
    ranked["target_weight"] = _target_weights(
        len(ranked), float(config["portfolio"]["cash_buffer"])
    )
    ranked["mode"] = "corrected"
    ranked["data_source"] = "AKShare:CSI constituents + Sina adjusted daily bars"
    ranked["first_round_selected"] = True
    ordered_columns = [
        "symbol",
        "rank",
        "msa_score",
        "regime",
        "si",
        "eai",
        "stai",
        "style_sources",
        "as_of_date",
        "target_weight",
        "regime_phase",
        "confidence",
        "si_norm",
        "eai_norm",
        "stai_norm",
        "momentum_score",
        "low_vol_score",
        "first_round_selected",
        "mode",
        "data_source",
    ]
    targets = ranked.reindex(columns=ordered_columns).reset_index(drop=True)

    resolved_output: Path | None = None
    if write_output:
        resolved_output = (
            Path(output_path)
            if output_path is not None
            else _repo_root() / "targets" / "latest_targets.csv"
        )
        resolved_output.parent.mkdir(parents=True, exist_ok=True)
        targets.to_csv(resolved_output, index=False, float_format="%.10g")
    return PipelineResult(
        as_of=effective_as_of,
        regime=current_regime,
        regime_phase=regime_phase,
        first_round_count=len(candidates),
        targets=targets,
        output_path=resolved_output,
    )

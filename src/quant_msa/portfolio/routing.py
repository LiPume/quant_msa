"""Regime-dependent style routing with stable deduplication."""

from __future__ import annotations

import math

ROUTING = {
    "defensive": {"low_volatility": 0.30, "dividend": 0.40, "value": 0.30},
    "neutral": {"quality": 0.50, "low_volatility": 0.30, "value": 0.20},
    "offensive": {"momentum": 0.45, "quality": 0.55},
}


def _counts(weights: dict[str, float], total: int) -> dict[str, int]:
    raw = {name: total * weight for name, weight in weights.items()}
    counts = {name: math.floor(value) for name, value in raw.items()}
    remaining = total - sum(counts.values())
    priority = sorted(
        weights,
        key=lambda name: (-(raw[name] - counts[name]), -weights[name], name),
    )
    for name in priority[:remaining]:
        counts[name] += 1
    return counts


def route_candidates(
    pools: dict[str, list[str]], regime: int, total: int = 50
) -> tuple[list[str], dict[str, list[str]], dict[str, int]]:
    """Route by state and deduplicate while preserving source ranking order."""
    route = "defensive" if regime < 0 else "neutral" if regime == 0 else "offensive"
    weights = ROUTING[route]
    counts = _counts(weights, total)
    combined: list[str] = []
    for style in weights:
        combined.extend(pools[style][: counts[style]])
    candidates = list(dict.fromkeys(combined))
    membership = {
        symbol: [style for style, symbols in pools.items() if symbol in symbols]
        for symbol in candidates
    }
    return candidates, membership, counts

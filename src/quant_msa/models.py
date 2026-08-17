"""Shared domain models. Codex should expand these conservatively."""
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class TargetPosition:
    symbol: str
    target_weight: float
    score: float | None = None
    reason: str | None = None


@dataclass(frozen=True)
class RegimeState:
    as_of: date
    raw_score: float
    label: int  # -2, -1, 0, 1, 2
    name: str

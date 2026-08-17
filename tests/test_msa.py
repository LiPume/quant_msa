
import numpy as np
import pandas as pd
import pytest

from quant_msa.msa.core import compute_msa_scores, compute_si, compute_stai


def test_si_is_finite_for_zero_dispersion():
    dates = pd.bdate_range("2026-01-01", periods=20)
    excess = pd.DataFrame({"A": [0.01] * 20}, index=dates)
    regimes = pd.Series([0] * 10 + [1] * 10, index=dates)
    result = compute_si(
        excess,
        regimes,
        min_regimes=2,
        min_regime_observations=5,
        epsilon=1e-6,
    )
    assert np.isfinite(result["A"])
    assert result["A"] == pytest.approx(1e6)


def test_eai_missing_history_and_weight_renormalization():
    dates = pd.bdate_range("2026-01-01", periods=16)
    as_of = dates[-1].date()
    excess = pd.DataFrame(
        {"A": np.linspace(0.0, 0.02, 16), "B": np.linspace(0.01, 0.03, 16)},
        index=dates,
    )
    regimes = pd.Series([0] * 15 + [1], index=dates)
    scores, phase, _ = compute_msa_scores(
        excess,
        regimes,
        ["A", "B"],
        as_of,
        min_regimes=2,
        min_eai_observations=2,
        min_transitions=2,
    )
    assert phase == "transition"
    assert scores["eai"].isna().all()
    assert scores["msa_score"].isna().all()

    regimes = pd.Series([0] * 16, index=dates)
    scores, _, _ = compute_msa_scores(
        excess,
        regimes,
        ["A", "B"],
        as_of,
        min_regimes=2,
        min_eai_observations=5,
        min_transitions=2,
    )
    assert scores["si"].isna().all()
    assert scores["stai"].isna().all()
    assert np.allclose(scores["msa_score"], scores["eai_norm"], equal_nan=False)


def test_stai_uses_actual_completed_transitions_only():
    dates = pd.bdate_range("2026-01-01", periods=20)
    regimes = pd.Series([0] * 5 + [1] * 5 + [-1] * 10, index=dates)
    excess = pd.DataFrame({"A": [0.0] * 20}, index=dates)
    excess.loc[dates[5:10], "A"] = 0.01
    excess.loc[dates[10:15], "A"] = 0.03
    result = compute_stai(
        excess,
        regimes,
        dates[-1].date(),
        post_window=5,
        min_transitions=2,
    )
    # Legacy intent observes the five trading days strictly after each change day.
    assert result["A"] == pytest.approx(0.019)

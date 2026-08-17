
import numpy as np
import pandas as pd

from quant_msa.regime.core import calculate_rsi, compute_regime_history


def _benchmark(periods: int = 420) -> pd.DataFrame:
    dates = pd.bdate_range("2024-01-01", periods=periods)
    x = np.arange(periods)
    returns = 0.0003 + 0.006 * np.sin(x / 13) + 0.002 * np.cos(x / 5)
    close = 1000 * np.exp(np.cumsum(returns))
    volume = 1e8 * (1.2 + 0.25 * np.sin(x / 9) + 0.1 * np.cos(x / 4))
    return pd.DataFrame({"date": dates, "close": close, "volume": volume})


def test_regime_history_is_unchanged_by_future_data():
    frame = _benchmark()
    as_of = frame.iloc[349]["date"].date()
    prefix = compute_regime_history(frame.iloc[:350], as_of)
    full = frame.copy()
    full.loc[full.index > 349, "close"] *= 10
    with_future = compute_regime_history(full, as_of)
    pd.testing.assert_frame_equal(prefix, with_future)


def test_rsi_edge_cases():
    assert calculate_rsi(pd.Series(range(30)), 14).iloc[-1] == 100
    assert calculate_rsi(pd.Series(range(30, 0, -1)), 14).iloc[-1] == 0
    assert calculate_rsi(pd.Series([5.0] * 30), 14).iloc[-1] == 50

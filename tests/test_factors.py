
import pandas as pd
import pytest

from quant_msa.factors.styles import (
    dividend_scores,
    momentum_scores,
    quality_scores,
    value_scores,
)


def test_momentum_ignores_future_rows():
    dates = pd.bdate_range("2026-01-01", periods=30)
    prices = pd.DataFrame(
        {
            "date": dates,
            "symbol": "000001.SZ",
            "close": list(range(10, 40)),
        }
    )
    as_of = dates[20].date()
    baseline = momentum_scores(prices.iloc[:21], as_of, lookback=20)
    modified = prices.copy()
    modified.loc[modified.index > 20, "close"] = 1_000_000
    with_future = momentum_scores(modified, as_of, lookback=20)
    pd.testing.assert_frame_equal(baseline.reset_index(drop=True), with_future.reset_index(drop=True))


def test_style_score_directions_and_corrected_gross_margin():
    fundamentals = pd.DataFrame(
        [
            {
                "symbol": "A",
                "net_profit": 2e8,
                "revenue": 10e8,
                "cost": 5e8,
                "equity": 10e8,
            },
            {
                "symbol": "B",
                "net_profit": 2e8,
                "revenue": 10e8,
                "cost": 6e8,
                "equity": 10e8,
            },
        ]
    )
    quality = quality_scores(fundamentals)
    assert quality.iloc[0]["symbol"] == "A"
    assert quality.set_index("symbol").loc["A", "gross_margin"] == pytest.approx(0.5)

    valuations = pd.DataFrame(
        {
            "symbol": ["cheap", "expensive", "middle"],
            "pb": [1.0, 5.0, 3.0],
            "pe": [5.0, 25.0, 15.0],
            "ps": [1.0, 5.0, 3.0],
            "pcf": [2.0, 10.0, 6.0],
        }
    )
    assert value_scores(valuations).iloc[0]["symbol"] == "cheap"
    dividends = pd.DataFrame(
        {"symbol": ["low", "high", "zero"], "dividend_yield_ttm": [0.02, 0.05, 0.0]}
    )
    result = dividend_scores(dividends)
    assert result["symbol"].tolist() == ["high", "low"]

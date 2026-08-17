from datetime import date

import numpy as np
import pandas as pd

from quant_msa.data.akshare_provider import AkshareSinaProvider
from quant_msa.factors.legacy_pools import load_legacy_style_pools
from quant_msa.pipeline import run_research_pipeline


class CachedSyntheticProvider(AkshareSinaProvider):
    """Network-free provider used to verify deterministic orchestration."""

    def __init__(self, as_of: date) -> None:
        self.universe_as_of = as_of
        legacy = load_legacy_style_pools()
        symbols = list(dict.fromkeys(symbol for pool in legacy.values() for symbol in pool))
        symbols.extend(f"9{i:05d}.SH" for i in range(300 - len(symbols)))
        self.symbols = symbols[:300]
        dates = pd.bdate_range(end=as_of, periods=520)
        x = np.arange(len(dates))
        market_returns = 0.0002 + 0.006 * np.sin(x / 12) + 0.003 * np.cos(x / 5)
        benchmark_close = 1000 * np.exp(np.cumsum(market_returns))
        self.benchmark = pd.DataFrame(
            {
                "date": dates,
                "close": benchmark_close,
                "volume": 1e8 * (1.3 + 0.2 * np.sin(x / 8) + 0.1 * np.cos(x / 3)),
            }
        )
        frames = []
        for i, symbol in enumerate(self.symbols):
            idiosyncratic = 0.0015 * np.sin(x / (4 + i % 11) + i / 9)
            drift = (i % 17 - 8) * 0.00001
            close = (20 + i / 10) * np.exp(np.cumsum(market_returns + idiosyncratic + drift))
            frames.append(
                pd.DataFrame(
                    {
                        "date": dates,
                        "symbol": symbol,
                        "close": close,
                        "volume": 1e6 + i * 1000 + x * 10,
                    }
                )
            )
        self.prices = pd.concat(frames, ignore_index=True)

    def get_universe_frame(self, as_of=None):
        return pd.DataFrame(
            {"date": pd.Timestamp(self.universe_as_of), "symbol": self.symbols, "name": self.symbols}
        )

    def get_benchmark_prices(self, start, end):
        return self.benchmark.loc[
            (self.benchmark["date"].dt.date >= start) & (self.benchmark["date"].dt.date <= end)
        ].copy()

    def get_prices(self, symbols, start, end):
        return self.prices.loc[
            self.prices["symbol"].isin(symbols)
            & (self.prices["date"].dt.date >= start)
            & (self.prices["date"].dt.date <= end)
        ].copy()


def test_full_pipeline_is_deterministic_and_outputs_unique_top30():
    as_of = date(2026, 8, 14)
    provider = CachedSyntheticProvider(as_of)
    first = run_research_pipeline(provider=provider, write_output=False)
    second = run_research_pipeline(provider=provider, write_output=False)
    pd.testing.assert_frame_equal(first.targets, second.targets)
    assert len(first.targets) == 30
    assert first.targets["symbol"].is_unique
    assert first.targets["rank"].tolist() == list(range(1, 31))
    assert first.targets["as_of_date"].nunique() == 1
    assert first.targets.iloc[0]["as_of_date"] == as_of.isoformat()
    assert first.targets["target_weight"].sum() <= 0.98 + 1e-10

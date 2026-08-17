"""Cached free-data adapter using CSI index constituents and Sina daily bars."""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path

import akshare as ak
import pandas as pd

from quant_msa.data.base import MarketDataProvider

LOGGER = logging.getLogger(__name__)


def normalize_symbol(code: str) -> str:
    """Convert a six-digit A-share code to the repository's vendor-neutral suffix form."""
    value = str(code).strip().zfill(6)
    exchange = "SH" if value.startswith(("5", "6", "9")) else "SZ"
    return f"{value}.{exchange}"


def to_sina_symbol(symbol: str) -> str:
    """Convert ``600519.SH`` to Sina's ``sh600519`` form."""
    code, exchange = symbol.split(".")
    return f"{exchange.lower()}{code}"


class AkshareSinaProvider(MarketDataProvider):
    """Fetch and cache current CSI300 membership plus adjusted Sina daily bars.

    The CSI endpoint exposes a dated current snapshot, not arbitrary historical
    membership. Therefore this provider rejects an ``as_of`` earlier than the
    snapshot instead of pretending current membership was known historically.
    """

    def __init__(
        self,
        cache_dir: Path | str = "data_cache/akshare",
        *,
        refresh: bool = False,
        max_workers: int = 1,
        retries: int = 3,
    ) -> None:
        self.cache_dir = Path(cache_dir)
        self.price_dir = self.cache_dir / "prices"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.price_dir.mkdir(parents=True, exist_ok=True)
        self.refresh = refresh
        self.max_workers = max_workers
        self.retries = retries
        self.universe_as_of: date | None = None

    def _read_csv(self, path: Path) -> pd.DataFrame:
        return pd.read_csv(path, parse_dates=["date"])

    def _write_csv(self, frame: pd.DataFrame, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(path, index=False)

    def get_universe_frame(self, as_of: date | None = None) -> pd.DataFrame:
        cache_path = self.cache_dir / "csi300_constituents.csv"
        if cache_path.exists() and not self.refresh:
            frame = self._read_csv(cache_path)
        else:
            raw = ak.index_stock_cons_csindex(symbol="000300")
            if raw.empty:
                raise RuntimeError("CSI300 constituent endpoint returned no rows")
            frame = pd.DataFrame(
                {
                    "date": pd.to_datetime(raw["日期"]),
                    "symbol": raw["成分券代码"].map(normalize_symbol),
                    "name": raw["成分券名称"].astype(str),
                }
            ).sort_values("symbol", kind="stable")
            self._write_csv(frame, cache_path)

        snapshot = frame["date"].max().date()
        if as_of is not None and as_of < snapshot:
            raise ValueError(
                f"provider only has CSI300 snapshot {snapshot}; refusing historical as_of {as_of}"
            )
        self.universe_as_of = snapshot
        return frame.copy()

    def get_universe(self, as_of: date) -> list[str]:
        return self.get_universe_frame(as_of)["symbol"].tolist()

    def get_benchmark_prices(self, start: date, end: date) -> pd.DataFrame:
        cache_path = self.cache_dir / "benchmark_sh000300.csv"
        if cache_path.exists() and not self.refresh:
            frame = self._read_csv(cache_path)
        else:
            frame = ak.stock_zh_index_daily(symbol="sh000300")
            if frame.empty:
                raise RuntimeError("Sina CSI300 history endpoint returned no rows")
            frame = frame.rename(columns=str.lower)
            frame["date"] = pd.to_datetime(frame["date"])
            frame = frame.sort_values("date", kind="stable")
            self._write_csv(frame, cache_path)
        return self._bounded(frame, start, end)

    def _fetch_symbol(self, symbol: str, start: date, end: date) -> pd.DataFrame:
        cache_path = self.price_dir / f"{symbol}.csv"
        if cache_path.exists() and not self.refresh:
            cached = self._read_csv(cache_path)
            if (
                not cached.empty
                # A calendar start commonly falls on a weekend/holiday; the
                # first cached trading day can therefore be a few days later.
                and cached["date"].min().date() <= start + timedelta(days=7)
                and cached["date"].max().date() >= end
            ):
                cached["symbol"] = symbol
                return self._bounded(cached, start, end)

        last_error: Exception | None = None
        for attempt in range(self.retries):
            try:
                frame = ak.stock_zh_a_daily(
                    symbol=to_sina_symbol(symbol),
                    start_date=start.strftime("%Y%m%d"),
                    end_date=end.strftime("%Y%m%d"),
                    adjust="qfq",
                )
                if frame is None or frame.empty:
                    raise RuntimeError("empty price history")
                frame = frame.rename(columns=str.lower)
                frame["date"] = pd.to_datetime(frame["date"])
                frame = frame.sort_values("date", kind="stable")
                self._write_csv(frame, cache_path)
                frame["symbol"] = symbol
                return self._bounded(frame, start, end)
            except Exception as exc:  # noqa: BLE001 - third-party network errors vary
                last_error = exc
                if attempt + 1 < self.retries:
                    time.sleep(0.5 * (attempt + 1))
        raise RuntimeError(f"failed to fetch {symbol}: {last_error}")

    @staticmethod
    def _bounded(frame: pd.DataFrame, start: date, end: date) -> pd.DataFrame:
        dates = pd.to_datetime(frame["date"])
        mask = (dates.dt.date >= start) & (dates.dt.date <= end)
        return frame.loc[mask].copy().reset_index(drop=True)

    def get_prices(self, symbols: list[str], start: date, end: date) -> pd.DataFrame:
        ordered_symbols = list(dict.fromkeys(symbols))
        frames: dict[str, pd.DataFrame] = {}
        errors: dict[str, str] = {}
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {
                executor.submit(self._fetch_symbol, symbol, start, end): symbol
                for symbol in ordered_symbols
            }
            for completed, future in enumerate(as_completed(futures), start=1):
                symbol = futures[future]
                try:
                    frames[symbol] = future.result()
                except Exception as exc:  # noqa: BLE001 - preserve per-symbol failures
                    errors[symbol] = str(exc)
                if completed % 25 == 0 or completed == len(ordered_symbols):
                    LOGGER.info(
                        "stock histories processed: %s/%s (failures=%s)",
                        completed,
                        len(ordered_symbols),
                        len(errors),
                    )

        if errors:
            LOGGER.warning("price fetch failures: %s", errors)
        if not frames:
            raise RuntimeError(f"no stock histories available; failures={errors}")
        coverage = len(frames) / len(ordered_symbols)
        if coverage < 0.90:
            raise RuntimeError(
                f"stock-history coverage {coverage:.1%} is below required 90%; failures={errors}"
            )
        combined = pd.concat(
            [frames[symbol] for symbol in ordered_symbols if symbol in frames],
            ignore_index=True,
        )
        combined["date"] = pd.to_datetime(combined["date"])
        return combined.sort_values(["date", "symbol"], kind="stable").reset_index(drop=True)

    def get_fundamentals(self, symbols: list[str], as_of: date) -> pd.DataFrame:
        """Return no rows until a source with reliable publish dates is configured."""
        return pd.DataFrame(columns=["symbol", "publish_date"])

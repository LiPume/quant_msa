"""Data-provider interfaces. Keep strategy logic independent from any vendor API."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

import pandas as pd


class MarketDataProvider(ABC):
    @abstractmethod
    def get_universe(self, as_of: date) -> list[str]:
        """Return point-in-time universe members. Never use future membership."""

    @abstractmethod
    def get_prices(self, symbols: list[str], start: date, end: date) -> pd.DataFrame:
        """Return adjusted OHLCV data with an explicit symbol/date index."""

    @abstractmethod
    def get_benchmark_prices(self, start: date, end: date) -> pd.DataFrame:
        """Return benchmark OHLCV data bounded by start and end."""

    @abstractmethod
    def get_fundamentals(self, symbols: list[str], as_of: date) -> pd.DataFrame:
        """Return only fundamentals published on or before as_of."""

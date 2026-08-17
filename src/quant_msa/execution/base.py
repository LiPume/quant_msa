"""Execution interface. Research code must not depend on SuperMind directly."""
from __future__ import annotations

from abc import ABC, abstractmethod

from quant_msa.models import TargetPosition


class BrokerAdapter(ABC):
    @abstractmethod
    def preview_rebalance(self, targets: list[TargetPosition]):
        """Return intended orders without sending them."""

    @abstractmethod
    def execute_rebalance(self, targets: list[TargetPosition], *, confirm: bool = False):
        """Send orders only when confirm=True and safety checks pass."""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.models import WalletStats, WalletPlan


class PlanProvider(ABC):
    @abstractmethod
    def build_plan(self, stats: WalletStats) -> WalletPlan:  # pragma: no cover
        raise NotImplementedError
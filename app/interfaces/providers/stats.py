from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from app.models import Wallet, WalletStats


class StatsProvider(ABC):
    """Получение статистики по аккаунту (очки + выполненные активности)."""

    @abstractmethod
    def fetch_stats(self, wallet: Wallet) -> Optional[WalletStats]:  # pragma: no cover
        """Возвращает AccountStats или None, если не удалось получить/распарсить."""
        raise NotImplementedError

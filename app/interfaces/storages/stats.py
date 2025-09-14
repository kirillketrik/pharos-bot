from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Iterable, List, Optional

from app.models import WalletStats
from app.enums import ActivityType


class StatsStorage(ABC):
    """Хранилище статистики аккаунтов."""

    # ---------- запись ----------
    @abstractmethod
    def save(self, stats: WalletStats) -> None:  # pragma: no cover
        raise NotImplementedError

    @abstractmethod
    def save_many(self, items: Iterable[WalletStats]) -> None:  # pragma: no cover
        raise NotImplementedError

    # ---------- чтение ----------
    @abstractmethod
    def load_all(self) -> List[WalletStats]:  # pragma: no cover
        raise NotImplementedError

    @abstractmethod
    def get_by_wallet(self, address: str) -> Optional[WalletStats]:  # pragma: no cover
        raise NotImplementedError

    # ---------- изменение ----------
    @abstractmethod
    def increment_activity(
        self,
        address: str,
        activity: ActivityType,
        delta: int = 1,
    ) -> Optional[WalletStats]:  # pragma: no cover
        """Увеличивает completed и возвращает актуальное состояние."""
        raise NotImplementedError
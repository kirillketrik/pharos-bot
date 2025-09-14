from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List

from app.models.wallet import WalletSeed


class WalletSeedProvider(ABC):
    """Источник сидов (приватные ключи + опции proxy/UA)."""

    @abstractmethod
    def load_seeds(self) -> List[WalletSeed]:  # pragma: no cover
        """Возвращает список WalletSeed, либо возбуждает исключение."""
        raise NotImplementedError

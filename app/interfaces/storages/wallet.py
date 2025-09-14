from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Iterable, List, Optional

from app.models.wallet import Wallet


class WalletStorage(ABC):
    """Хранилище объектов Wallet."""

    # --- запись ----------------------------------------------------
    @abstractmethod
    def save_many(self, wallets: Iterable[Wallet]) -> None:  # pragma: no cover
        raise NotImplementedError

    @abstractmethod
    def save(self, wallet: Wallet) -> None:  # pragma: no cover
        raise NotImplementedError

    # --- чтение ----------------------------------------------------
    @abstractmethod
    def load_all(self) -> List[Wallet]:  # pragma: no cover
        raise NotImplementedError

    @abstractmethod
    def get_by_address(self, address: str) -> Optional[Wallet]:  # pragma: no cover
        raise NotImplementedError
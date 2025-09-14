from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterable, List

from app.models.wallet import (
    Wallet,
    WalletSeed,
)


class WalletProvider(ABC):
    @abstractmethod
    def build(self, seeds: Iterable[WalletSeed]) -> List[Wallet]:
        raise NotImplementedError

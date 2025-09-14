from __future__ import annotations

from abc import ABC, abstractmethod

from web3 import Web3

from app.models.wallet import Wallet


class Web3Provider(ABC):
    @abstractmethod
    def get_web3(self, wallet: Wallet) -> Web3:  # pragma: no cover
        raise NotImplementedError

from abc import ABC, abstractmethod

from web3 import Web3
from web3.contract import Contract


class ContractProvider(ABC):
    @abstractmethod
    def get_contract(self, name: str, web3: Web3, address: str) -> Contract:
        ...

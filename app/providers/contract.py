import json
from pathlib import Path
from threading import Lock
from typing import Any, Union, Dict, List

from web3 import Web3
from web3.contract import Contract

from app.interfaces.providers.contract import ContractProvider
from app.utils.exception import ContractNotFoundError


class DefaultContractProvider(ContractProvider):
    def __init__(self, contract_dir: Union[Path, str]):
        self.contract_dir = Path(str(contract_dir))
        self.cache: Dict[str, List[Dict[str, Any]]] = {}
        self.lock = Lock()

    def _load_abi(self, name: str) -> List[Dict[str, Any]]:
        abi_path = self.contract_dir / f"{name}.json"
        if not abi_path.exists():
            raise ContractNotFoundError(f"ABI file {abi_path} not found")
        with abi_path.open() as f:
            abi = json.load(f)
        if not isinstance(abi, list):
            raise ValueError(f"ABI in {abi_path} is not a list (invalid ABI file)")
        return abi

    def get_contract(self, name: str, web3: Web3, address: str) -> Contract:
        with self.lock:
            abi = self.cache.get(name)
            if abi is None:
                abi = self._load_abi(name)
                self.cache[name] = abi

        contract = web3.eth.contract(
            address=web3.to_checksum_address(address),
            abi=abi
        )
        return contract

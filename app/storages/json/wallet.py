from pathlib import Path
from typing import Optional

from app.interfaces.storages.wallet import WalletStorage
from app.models.wallet import Wallet
from .base import JsonFileStorage


class JsonFileWalletStorage(JsonFileStorage[Wallet], WalletStorage):
    def __init__(self, path: str | Path) -> None:
        super().__init__(path)

    def key_of(self, model: Wallet) -> str:
        return model.address.lower()

    @property
    def model_cls(self) -> type[Wallet]:
        return Wallet

    def _serialize_item(self, model: Wallet) -> dict:
        d = super()._serialize_item(model)
        d["credentials"]["private_key"] = model.credentials.private_key.get_secret_value()
        if model.credentials.jwt_token is not None:
            d["credentials"]["jwt_token"] = model.credentials.jwt_token.get_secret_value()
        return d

    def get_by_address(self, address: str) -> Optional[Wallet]:
        return self.get(address)

    def _key_field_name(self) -> str:
        return 'address'
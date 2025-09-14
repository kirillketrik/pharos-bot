from __future__ import annotations

from typing import Iterable, List, Dict

from eth_account import Account
from pydantic import SecretStr
from web3 import Web3

from app.interfaces.storages.wallet import WalletStorage
from app.interfaces.providers.login import LoginProvider
from app.interfaces.providers.wallet import WalletProvider
from app.models.wallet import Wallet, WalletSeed, Credentials, NetworkProfile, Social
from app.utils.proxy import normalize_proxy


class DefaultWalletProvider(WalletProvider):
    def __init__(
            self,
            login_provider: LoginProvider,
            wallet_storage: WalletStorage,
    ) -> None:
        self.login_provider = login_provider
        self.wallet_storage = wallet_storage

    def build(self, seeds: Iterable[WalletSeed]) -> List[Wallet]:
        new_wallets: list[Wallet] = []

        existed: Dict[str, Wallet] = {
            w.address: w for w in self.wallet_storage.load_all()
        }

        if len(existed) > 0:
            last_id = max(w.id for w in existed.values()) + 1
        else:
            last_id = 1

        for seed in seeds:
            address = self._get_address_from_seed(seed)

            if address in existed:
                continue

            wallet = Wallet(
                id=last_id,
                address=address,
                credentials=Credentials(
                    private_key=seed.private_key,
                    jwt_token=SecretStr("")  # временно пусто
                ),
                network=NetworkProfile(
                    proxy=normalize_proxy(seed.proxy),
                    user_agent=seed.user_agent,
                ),
                social=Social(
                    twitter=seed.twitter,
                    discord=seed.discord,
                )
            )
            last_id += 1

            jwt = self.login_provider.obtain_jwt(wallet)
            wallet.credentials.jwt_token = SecretStr(jwt)

            new_wallets.append(wallet)

        self.wallet_storage.save_many(new_wallets)

        return list(existed.values()) + new_wallets

    @staticmethod
    def _get_address_from_seed(seed: WalletSeed) -> str:
        address = Account.from_key(seed.private_key.get_secret_value()).address
        return Web3.to_checksum_address(address)

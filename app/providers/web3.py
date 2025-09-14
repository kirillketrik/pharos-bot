import os
from typing import Dict, Tuple

from web3 import Web3

from app.interfaces import Web3Provider
from app.models import Wallet
from app.utils.proxy import build_proxy_config


class DefaultWeb3Provider(Web3Provider):
    """
    Универсальный HTTP-провайдер с кэшем.
    Ключ кэша = (rpc_url, proxy, user_agent).
    """

    DEFAULT_RPC_URL = "https://testnet.dplabs-internal.com"

    def __init__(
            self,
            rpc_url: str | None = None,
            *,
            timeout: int | None = None,
    ) -> None:
        self.rpc_url = rpc_url or os.getenv("RPC_URL", self.DEFAULT_RPC_URL)
        self.timeout = timeout or int(os.getenv("RPC_TIMEOUT", "60"))
        self._cache: Dict[Tuple[str, str | None, str | None], Web3] = {}

    # ──────────────────────────────────────────────────────────────
    #  Public
    # ──────────────────────────────────────────────────────────────
    def get_web3(self, wallet: Wallet) -> Web3:
        key = (self.rpc_url, wallet.network.proxy, wallet.network.user_agent)

        if key not in self._cache:
            self._cache[key] = self._create_web3(wallet)

        return self._cache[key]

    # ──────────────────────────────────────────────────────────────
    #  Internal helpers
    # ──────────────────────────────────────────────────────────────
    def _create_web3(self, wallet: Wallet) -> Web3:
        request_kwargs = {
            "timeout": self.timeout,
            "headers": {"User-Agent": wallet.network.user_agent},
        }

        if wallet.network.proxy:
            request_kwargs["proxies"] = build_proxy_config(wallet.network.proxy)

        http_provider = self._build_http_provider(self.rpc_url, request_kwargs)
        web3 = Web3(http_provider)

        # «Ping» для гарантии доступности RPC; поднимет исключение, если недоступен.
        _ = web3.eth.block_number
        return web3

    @staticmethod
    def _build_http_provider(rpc_url: str, request_kwargs: dict) -> Web3.HTTPProvider:
        """
        Вынесено в отдельный метод, чтобы можно было переопределить
        через WebSocketProvider / IPCProvider в наследниках.
        """
        return Web3.HTTPProvider(rpc_url, request_kwargs=request_kwargs)

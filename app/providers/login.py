# app/providers/login_provider.py
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Final, Dict

from eth_account import Account
from eth_account.messages import encode_defunct
from eth_utils import to_hex

from app.interfaces.providers.login import LoginProvider
from app.interfaces.providers.network import NetworkProvider
from app.interfaces.providers.web3 import Web3Provider
from app.models.wallet import Wallet
from app.utils.exception import LoginError

log = logging.getLogger(__name__)


class DefaultLoginProvider(LoginProvider):
    """
    POST /user/login к Pharos Network.

    • Формирует SIWE-сообщение строго в ожидаемом формате;
    • Подписывает его private-key’ем кошелька;
    • Делает до 3-х попыток запроса.
    """

    _BASE_API: Final[str] = "https://api.pharosnetwork.xyz"
    _CHAIN_ID: Final[int] = 688688
    _DOMAIN:   Final[str] = "testnet.pharosnetwork.xyz"
    _REF_CODE: Final[str] = "SnvVDEHLEKR4cenZ"

    # Шаблон текста, который требуется подписывать
    _MESSAGE_TEMPLATE: Final[str] = (
        "{domain} wants you to sign in with your Ethereum account:\n"
        "{address}\n\n"
        "I accept the Pharos Terms of Service: "
        "{domain}/privacy-policy/Pharos-PrivacyPolicy.pdf\n\n"
        "URI: https://{domain}\n\n"
        "Version: 1\n\n"
        "Chain ID: {chain_id}\n\n"
        "Nonce: {nonce}\n\n"
        "Issued At: {issued_at}"
    )

    def __init__(
        self,
        network_provider: NetworkProvider,
        web3_provider: Web3Provider,
    ) -> None:
        self._net  = network_provider
        self._web3 = web3_provider
        self._nonce_cache: Dict[str, int] = {}

    # ------------------------------------------------------------------
    #  LoginProvider
    # ------------------------------------------------------------------
    def obtain_jwt(self, wallet: Wallet) -> str:
        payload = self._build_payload(wallet)
        url = f"{self._BASE_API}/user/login"

        for attempt in range(1, 4):
            log.debug("login attempt %s for %s", attempt, wallet.address)
            try:
                resp = self._net.send_request(
                    method="POST",
                    url=url,
                    json=payload,
                    headers={"Authorization": "Bearer null"},  # требуется бекендом
                    wallet=wallet,
                    timeout=30,
                )
                if resp and resp.get("code") == 0:
                    jwt_token: str = resp["data"]["jwt"]
                    log.info("obtained JWT for %s", wallet.address)
                    return jwt_token

                log.warning("unexpected login response for %s: %s", wallet.address, resp)
            except Exception as exc:
                log.exception("login error for %s: %s", wallet.address, exc)

            time.sleep(2)  # маленький бэк-офф

        raise LoginError(f"cannot login wallet {wallet.address}")

    # ------------------------------------------------------------------
    #  internals
    # ------------------------------------------------------------------
    def _build_payload(self, wallet: Wallet) -> dict:
        """
        Формирует словарь, полностью совпадающий с тем,
        что ожидает endpoint /user/login.
        """
        nonce = self._get_nonce(wallet)
        issued_at = (
            datetime.now(timezone.utc)
            .strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        )

        message = self._MESSAGE_TEMPLATE.format(
            domain=self._DOMAIN,
            address=wallet.address,
            chain_id=self._CHAIN_ID,
            nonce=nonce,
            issued_at=issued_at,
        )

        signature = self._sign_message(wallet, message)

        return {
            "address": wallet.address,
            "signature": signature,
            "wallet": "MetaMask",
            "nonce": str(nonce),
            "chain_id": str(self._CHAIN_ID),
            "timestamp": issued_at,
            "domain": self._DOMAIN,
            "invite_code": self._REF_CODE,
        }

    # ------------------------------------------------------------------
    def _get_nonce(self, wallet: Wallet) -> int:
        """
        Берём nonce из кэша или запрашиваем через RPC (pending nonce),
        чтобы не тратить лишние запросы.
        """
        if wallet.address in self._nonce_cache:
            return self._nonce_cache[wallet.address]

        w3 = self._web3.get_web3(wallet)
        nonce = w3.eth.get_transaction_count(wallet.address, "pending")
        self._nonce_cache[wallet.address] = nonce
        return nonce

    @staticmethod
    def _sign_message(wallet: Wallet, message: str) -> str:
        encoded = encode_defunct(text=message)
        signed = Account.sign_message(
            encoded,
            private_key=wallet.credentials.private_key.get_secret_value(),
        )
        return to_hex(signed.signature)
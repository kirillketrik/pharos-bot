from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.interfaces.activity import Activity
from app.interfaces.providers.network import NetworkProvider
from app.models.wallet import Wallet
from app.utils.exception import ActivityError, FaucetAlreadyClaimedError

log = logging.getLogger(__name__)


class FaucetActivity(Activity):
    """
    1. GET /faucet/status?address=…
    2. Если `is_able_to_faucet == true`  → POST /faucet/daily
    3. Иначе бросаем FaucetError с понятным сообщением.
    """

    _BASE_API = "https://api.pharosnetwork.xyz"

    def __init__(self, network_provider: NetworkProvider) -> None:
        self._net = network_provider

    # ------------------------------------------------------------------
    #  Activity
    # ------------------------------------------------------------------
    def execute(self, wallet: Wallet) -> str:
        headers = {
            "Authorization": f"Bearer {wallet.credentials.jwt_token.get_secret_value()}",
        }

        # ── 1. Проверяем возможность получить кран
        status_url = f"{self._BASE_API}/faucet/status"
        status_resp = self._net.send_request(
            method="GET",
            url=status_url,
            params={"address": wallet.address},
            headers=headers,
            wallet=wallet,
            timeout=30,
        ) or {}

        data = status_resp.get("data", {})
        if data.get("is_able_to_faucet"):
            # ── 2. Кран доступен – пытаемся забрать
            self._claim(wallet, headers)
            return "claimed"

        # ── 3. Кран недоступен: формируем информативное сообщение
        ts = data.get("avaliable_timestamp")
        if ts:
            next_time = datetime.fromtimestamp(int(ts), tz=timezone.utc)
            raise FaucetAlreadyClaimedError(
                f"faucet already claimed, next claim available at {next_time.strftime('%Y-%m-%d %H:%M:%S')}"
            )

        raise ActivityError(f"unable to claim faucet: {data}")

    # ------------------------------------------------------------------
    #  internals
    # ------------------------------------------------------------------
    def _claim(self, wallet: Wallet, headers: dict) -> None:
        claim_url = f"{self._BASE_API}/faucet/daily"
        resp = self._net.send_request(
            method="POST",
            url=claim_url,
            json={"address": wallet.address},
            headers=headers,
            wallet=wallet,
            timeout=30,
        ) or {}

        if resp.get("msg") != "ok":
            # бекенд может вернуть текст ошибки в msg
            raise ActivityError(resp.get("msg", "unknown faucet error"))

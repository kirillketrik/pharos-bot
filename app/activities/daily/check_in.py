from __future__ import annotations

import logging

from app.interfaces.activity import Activity
from app.interfaces.providers.network import NetworkProvider
from app.models.wallet import Wallet
from app.utils.exception import AlreadySignedInTodayError, ActivityError

log = logging.getLogger(__name__)


class CheckInActivity(Activity):
    """
    POST /sign/in к Pharos Network.

    Успех – метод завершается без исключения.
    Ошибка (в том числе «уже отмечались сегодня») – возбуждает CheckInError.
    """

    _BASE_API = "https://api.pharosnetwork.xyz"

    def __init__(self, network_provider: NetworkProvider) -> None:
        self._net = network_provider

    # ------------------------------------------------------------------
    #  Activity
    # ------------------------------------------------------------------
    def execute(self, wallet: Wallet) -> str:
        signin_url = f"{self._BASE_API}/sign/in"

        headers = {
            "Authorization": f"Bearer {wallet.credentials.jwt_token.get_secret_value()}",
        }

        payload = {"address": wallet.address}

        resp = self._net.send_request(
            method="POST",
            url=signin_url,
            headers=headers,
            json=payload,  # отправляем как JSON
            wallet=wallet,
            timeout=30,
        )

        msg = (resp or {}).get("msg")
        if msg == "ok":
            log.info("check-in success for %s", wallet.address)
            return "check-in success"
        if msg == "already signed in today":
            raise AlreadySignedInTodayError("already signed in today")

        raise ActivityError(f"unexpected response: {resp}")

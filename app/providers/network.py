from __future__ import annotations

from collections import defaultdict
from typing import Any, Mapping, MutableMapping, Tuple

import requests

from app.interfaces.providers.network import NetworkProvider
from app.models.wallet import Wallet
from app.utils.proxy import build_proxy_config


class DefaultNetworkProvider(NetworkProvider):
    """
    • Имеет кэш requests.Session по (proxy, user_agent).
    • Автоматически подставляет заголовки Accept/Origin и т.д.
    """

    _BASE_HEADERS = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Origin": "https://testnet.pharosnetwork.xyz",
        "Referer": "https://testnet.pharosnetwork.xyz/",
        "Content-Type": "application/json",
    }

    def __init__(self) -> None:
        # key = (proxy, user_agent)
        self._sessions: defaultdict[Tuple[str | None, str | None], requests.Session] = defaultdict(
            requests.Session
        )

    def send_request(
            self,
            method: str,
            url: str,
            *,
            wallet: Wallet | None = None,
            headers: Mapping[str, str] | None = None,
            json: Any | None = None,
            data: Mapping[str, Any] | None = None,
            params: Mapping[str, Any] | None = None,
            timeout: float | None = None,
    ) -> MutableMapping[str, Any] | None:
        session = self._choose_session(wallet)

        req_headers = dict(self._BASE_HEADERS)
        if wallet and wallet.network.user_agent:
            req_headers["User-Agent"] = wallet.network.user_agent
        if headers:
            req_headers.update(headers)

        try:
            resp = session.request(
                method=method,
                url=url,
                headers=req_headers,
                json=json,
                data=data,
                params=params,
                timeout=timeout,
            )
            if resp.status_code != 200:
                return None
            return resp.json()
        except (requests.RequestException, ValueError) as exc:
            return None

    def _choose_session(self, wallet: Wallet | None) -> requests.Session:
        """
        Выдаёт (или создаёт) Session с нужными прокси.
        Ключом кэша служит пара (proxy, user_agent).
        """
        proxy = wallet.network.proxy if wallet else None
        ua = wallet.network.user_agent if wallet else None
        key = (proxy, ua)

        sess = self._sessions[key]
        # При первом обращении к defaultdict(Session) будет создан пустой Session.
        if not hasattr(sess, "_configured"):
            proxies = build_proxy_config(proxy)
            sess.proxies.update(proxies)
            sess._configured = True  # type: ignore[attr-defined]

        return sess

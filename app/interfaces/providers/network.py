from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Mapping, MutableMapping

from app.models.wallet import Wallet


class NetworkProvider(ABC):
    @abstractmethod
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
    ) -> MutableMapping[str, Any] | None:  # pragma: no cover
        raise NotImplementedError

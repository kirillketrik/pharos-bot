from __future__ import annotations

from abc import ABC, abstractmethod

from app.models.wallet import Wallet


class LoginProvider(ABC):
    @abstractmethod
    def obtain_jwt(self, wallet: Wallet) -> str:
        """Возвращает свежий JWT-токен или возбуждает исключение."""
        raise NotImplementedError
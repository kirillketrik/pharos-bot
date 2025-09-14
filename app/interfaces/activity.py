from __future__ import annotations
from abc import ABC, abstractmethod

from app.models.wallet import Wallet


class Activity(ABC):
    """
    Контракт для «единицы работы» над кошельком.
    Реализация сама решает, что именно делать: отправлять tx, вызывать API
    или что-то ещё. Ошибки следует пробрасывать наружу, чтобы вызывающий
    код мог их обработать (ретраи, логирование и пр.).
    """

    @abstractmethod
    def execute(self, wallet: Wallet) -> str:  # pragma: no cover
        """
        Выполняет активность для указанного кошелька.
        Должна возбуждать исключение при неуспехе.
        При успехе возвращает сообщение
        """
        raise NotImplementedError

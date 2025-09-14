from __future__ import annotations
import json
from pathlib import Path
from typing import List

from pydantic import SecretStr, ValidationError

from app.interfaces.providers.wallet_seed import WalletSeedProvider
from app.models.wallet import WalletSeed


class JsonWalletSeedProvider(WalletSeedProvider):
    """
    Читает JSON-файл вида:

        [
          {
            "private_key": "0xabc123...",
            "proxy": "127.0.0.1:8000",          # опционально
            "user_agent": "Mozilla/5.0 ..."     # опционально
          },
          ...
        ]
    """

    def __init__(self, path: str | Path) -> None:
        self._file = Path(path).expanduser()

    # ------------------------------------------------------------------
    #  WalletSeedSource
    # ------------------------------------------------------------------
    def load_seeds(self) -> List[WalletSeed]:
        raw = self._read_raw()
        seeds: list[WalletSeed] = []
        for idx, entry in enumerate(raw, 1):
            try:
                seeds.append(_deserialize_seed(entry))
            except ValidationError as exc:
                raise ValueError(
                    f"Invalid seed entry #{idx} in {self._file}: {exc}"
                ) from exc
        return seeds

    # ------------------------------------------------------------------
    #  внутренние утилиты
    # ------------------------------------------------------------------
    def _read_raw(self) -> list[dict]:
        if not self._file.exists():
            raise FileNotFoundError(f"Seed file not found: {self._file}")
        with self._file.open("r", encoding="utf-8") as fp:
            return json.load(fp)


def _deserialize_seed(data: dict) -> WalletSeed:
    """
    Преобразует словарь из JSON → WalletSeed.
    Поле private_key превращается в SecretStr.
    """
    return WalletSeed(
        private_key=SecretStr(data["private_key"]),
        proxy=data.get("proxy"),
        user_agent=data.get("user_agent"),
        twitter=data.get("twitter"),
        discord=data.get("discord"),
    )

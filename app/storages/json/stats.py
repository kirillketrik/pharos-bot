from pathlib import Path
from typing import Optional

from app.enums import ActivityType
from app.interfaces.storages.stats import StatsStorage
from app.models import WalletStats, ActivityStats
from .base import JsonFileStorage


class JsonFileStatsStorage(JsonFileStorage[WalletStats], StatsStorage):
    """Хранилище статистики в одном JSON-файле."""

    def __init__(self, path: str | Path) -> None:
        super().__init__(path)

    def key_of(self, model: WalletStats) -> str:
        return model.wallet_address.lower()

    @property
    def model_cls(self) -> type[WalletStats]:
        return WalletStats

    def increment_activity(
            self,
            address: str,
            activity: ActivityType,
            delta: int = 1,
    ) -> Optional[WalletStats]:
        stats = self.get(address)
        if stats is None:
            return None

        for act in stats.activities:
            if act.type == activity:
                act.completed += delta
                break
        else:
            stats.activities.append(ActivityStats(type=activity, completed=delta))

        self.save(stats)
        return stats

    def get_by_wallet(self, address: str) -> Optional[WalletStats]:
        return self.get(address)

    def _key_field_name(self) -> str:
        return 'wallet_address'

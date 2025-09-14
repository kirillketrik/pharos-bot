from __future__ import annotations

from typing import Any, Dict, Optional

from requests.exceptions import RequestException

from app.interfaces.providers.network import NetworkProvider
from app.interfaces.providers.stats import StatsProvider
from app.interfaces.storages.stats import StatsStorage
from app.models import Wallet, WalletStats, ActivityStats
from app.utils.activity import TASK_ID_TO_TYPE


class DefaultStatsProvider(StatsProvider):
    _API_BASE = "https://api.pharosnetwork.xyz"
    # https://api.pharosnetwork.xyz/user/tasks?address=0x104d7000dB55704400d4d73C693e82631Cca730e
    def __init__(
            self,
            network_provider: NetworkProvider,
            stats_storage: StatsStorage,
            api_base: str = _API_BASE
    ) -> None:
        self._net = network_provider
        self._storage = stats_storage
        self._api = api_base

    # ────────────────────────────── public ─────────────────────────────
    def fetch_stats(self, wallet: Wallet) -> Optional[WalletStats]:
        stats = self._storage.get_by_wallet(address=wallet.address)

        if isinstance(stats, WalletStats) and stats.fresh:
            return stats

        profile = self._make_request(
            url=f"{self._api}/user/profile",
            params={"address": wallet.address},
            wallet=wallet,
        )
        tasks = self._make_request(
            url=f"{self._api}/user/tasks",
            params={"address": wallet.address},
            wallet=wallet,
        )
        if not (profile and tasks):
            return stats

        stats = self._build_stats(profile, tasks, wallet_address=wallet.address)
        self._storage.save(stats)
        return stats

    # ───────────────────────────── internals ───────────────────────────
    def _make_request(
            self,
            *,
            url: str,
            params: Dict[str, str],
            wallet: Wallet,
    ) -> Optional[Dict[str, Any]]:
        try:
            data = self._net.send_request(
                method="GET",
                url=url,
                headers={
                    "Authorization": f"Bearer {wallet.credentials.jwt_token.get_secret_value()}",
                },
                params=params,
                wallet=wallet,
            )
            return data if isinstance(data, dict) and data.get("code") == 0 else None
        except RequestException:
            return None

    # ------------------------------------------------------------------
    @staticmethod
    def _build_stats(
            profile_data: Dict[str, Any],
            tasks_data: Dict[str, Any],
            wallet_address: str,
    ) -> WalletStats:
        points = profile_data.get("data", {}).get("user_info", {}).get("TotalPoints", 0)
        print(tasks_data)
        activities = {
            activity: ActivityStats(type=activity, required=required, completed=0)
            for activity, required in TASK_ID_TO_TYPE.values()
        }

        # учитываем выполненные задания
        for task in tasks_data.get("data", {}).get("user_tasks", []):
            task_id = task.get("TaskId", 0)
            completed = task.get("CompleteTimes", 0)
            activity, required = TASK_ID_TO_TYPE.get(task_id, (None, None))

            if activity:
                activities[activity].completed = completed

        activities = activities.values()

        return WalletStats(points=points, activities=activities, wallet_address=wallet_address)

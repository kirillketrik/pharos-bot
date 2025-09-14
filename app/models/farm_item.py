from typing import Optional

from pydantic import BaseModel

from app.enums import ActivityType
from app.models import Wallet, WalletStats, WalletPlan, ActivityStats


class FarmItem(BaseModel):
    wallet: Wallet
    stats: WalletStats
    plan: WalletPlan

    def get_stat(self, activity_type: ActivityType) -> Optional[ActivityStats]:
        for stat in self.stats.activities:
            if stat.type == activity_type:
                return stat
        return None

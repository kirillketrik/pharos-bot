from typing import List

from app.interfaces import WalletSeedProvider, WalletProvider, StatsProvider, PlanProvider, FarmItemsProvider
from app.models import FarmItem


class DefaultFarmItemsProvider(FarmItemsProvider):
    def __init__(
            self,
            wallet_seeds_provider: WalletSeedProvider,
            wallet_provider: WalletProvider,
            stats_provider: StatsProvider,
            plan_provider: PlanProvider,
    ):
        self.wallet_seeds_provider = wallet_seeds_provider
        self.wallet_provider = wallet_provider
        self.stats_provider = stats_provider
        self.plan_provider = plan_provider

    def get_farm_items(
            self
    ) -> List[FarmItem]:
        seeds = self.wallet_seeds_provider.load_seeds()
        wallets = self.wallet_provider.build(seeds=seeds)
        farm_items = []

        for wallet in wallets:
            wallet_stats = self.stats_provider.fetch_stats(wallet=wallet)
            wallet_plan = self.plan_provider.build_plan(stats=wallet_stats)
            farm_items.append(
                FarmItem(
                    wallet=wallet,
                    plan=wallet_plan,
                    stats=wallet_stats,
                )
            )

        return farm_items

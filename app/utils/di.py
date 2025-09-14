from pathlib import Path

from dishka import Provider, Scope, provide

from app.interfaces import *
from app.providers.contract import DefaultContractProvider
from app.providers.farm_items import DefaultFarmItemsProvider
from app.providers.login import DefaultLoginProvider
from app.providers.network import DefaultNetworkProvider
from app.providers.plan import DefaultPlanProvider
from app.providers.stats import DefaultStatsProvider
from app.providers.wallet import DefaultWalletProvider
from app.providers.wallet_seed import JsonWalletSeedProvider
from app.providers.web3 import DefaultWeb3Provider
from app.storages.json.stats import JsonFileStatsStorage
from app.storages.json.wallet import JsonFileWalletStorage


class DefaultDependenciesProvider(Provider):
    scope = Scope.APP

    def __init__(
            self,
            contract_dir: Path,
            wallets_file: Path,
            stats_file: Path,
            seeds_file: Path,
            rpc_url: str | None = None
    ):
        super().__init__()
        self.contract_dir = contract_dir
        self.wallets_file = wallets_file
        self.stats_file = stats_file
        self.seeds_file = seeds_file
        self.rpc_url = rpc_url

    @provide
    def get_wallet_storage(self) -> WalletStorage:
        return JsonFileWalletStorage(
            path=self.wallets_file
        )

    @provide
    def get_stats_storage(self) -> StatsStorage:
        return JsonFileStatsStorage(
            path=self.stats_file
        )

    @provide
    def get_network_provider(self) -> NetworkProvider:
        return DefaultNetworkProvider()

    @provide
    def get_web3_provider(self) -> Web3Provider:
        return DefaultWeb3Provider(rpc_url=self.rpc_url)

    @provide
    def get_contract_provider(self) -> ContractProvider:
        return DefaultContractProvider(
            contract_dir=self.contract_dir,
        )

    @provide
    def get_login_provider(self) -> LoginProvider:
        return DefaultLoginProvider(
            network_provider=self.get_network_provider(),
            web3_provider=self.get_web3_provider(),
        )

    @provide
    def get_wallet_seed_provider(self) -> WalletSeedProvider:
        return JsonWalletSeedProvider(path=self.seeds_file)

    @provide
    def get_wallet_provider(self) -> WalletProvider:
        return DefaultWalletProvider(
            login_provider=self.get_login_provider(),
            wallet_storage=self.get_wallet_storage(),
        )

    @provide
    def get_stats_provider(self) -> StatsProvider:
        return DefaultStatsProvider(
            network_provider=self.get_network_provider(),
            stats_storage=self.get_stats_storage(),
        )

    @provide
    def get_plan_provider(self) -> PlanProvider:
        return DefaultPlanProvider()

    @provide
    def get_farm_items_provider(self) -> FarmItemsProvider:
        return DefaultFarmItemsProvider(
            wallet_seeds_provider=self.get_wallet_seed_provider(),
            wallet_provider=self.get_wallet_provider(),
            stats_provider=self.get_stats_provider(),
            plan_provider=self.get_plan_provider(),
        )

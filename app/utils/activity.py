from typing import List, Optional

from app.activities import *
from app.enums import ActivityType
from app.interfaces import Activity, NetworkProvider, Web3Provider, ContractProvider
from app.models import PlanItem
from app.name_generators import RandomNameGenerator

TASK_ID_TO_TYPE: dict[int, tuple[ActivityType, int]] = {
    101: (ActivityType.ZENITH_SWAP, 91),
    102: (ActivityType.ZENITH_LIQUIDITY, 91),
    103: (ActivityType.SEND_TO_FRIENDS, 91),
    104: (ActivityType.PHAROS_IDENTITY, 91),
    105: (ActivityType.NFT, 0),
    106: (ActivityType.FAROSWAP_LIQUIDITY, 91),
    107: (ActivityType.FAROSWAP_SWAP, 91),
    108: (ActivityType.PRIMUS, 91),
    109: (ActivityType.FIAMMA, 91),
    110: (ActivityType.AUTO_STAKING, 91),
    111: (ActivityType.BROKEX, 91),
    112: (ActivityType.AQUAFLUX, 1),
    114: (ActivityType.OPENFI, 91),
}

TYPE_TO_CLASS: dict[ActivityType, Activity] = {
    ActivityType.ZENITH_SWAP: ZenithSwapActivity,
    ActivityType.ZENITH_LIQUIDITY: ZenithLiquidityActivity,
    ActivityType.SEND_TO_FRIENDS: SendTokensViaAddressActivity,
    ActivityType.PHAROS_IDENTITY: PharosIdentityActivity,
    ActivityType.FAROSWAP_LIQUIDITY: FaroswapLiquidityActivity,
    ActivityType.FAROSWAP_SWAP: FaroswapSwapActivity,
    ActivityType.PRIMUS: SendTokensViaSocialActivity,
    ActivityType.AUTO_STAKING: AutoStakingActivity,
    ActivityType.BROKEX: BrokexActivity,
    ActivityType.OPENFI: OpenFiActivity
}


def get_activity(plan_item: PlanItem, activities: List[Activity]) -> Optional[Activity]:
    activity_class = TYPE_TO_CLASS.get(plan_item.activity)

    if not activity_class: return None

    for activity in activities:
        if isinstance(activity, activity_class):
            return activity

    return None


def get_daily_activities(network_provider: NetworkProvider) -> List[Activity]:
    return [
        CheckInActivity(network_provider=network_provider),
        FaucetActivity(network_provider=network_provider)
    ]


def get_common_activities(
        network_provider: NetworkProvider,
        web3_provider: Web3Provider,
        contract_provider: ContractProvider
) -> List[Activity]:
    return [
        AutoStakingActivity(
            contract_provider=contract_provider,
            web3_provider=web3_provider,
        ),
        BrokexActivity(
            contract_provider=contract_provider,
            web3_provider=web3_provider,
            network_provider=network_provider
        ),
        FaroswapLiquidityActivity(
            web3_provider=web3_provider,
            contract_provider=contract_provider,
        ),
        ZenithLiquidityActivity(
            web3_provider=web3_provider,
            contract_provider=contract_provider,
        ),
        PharosIdentityActivity(
            config=PharosIdentityActivityConfig(),
            name_generator=RandomNameGenerator(),
            contract_provider=contract_provider,
            web3_provider=web3_provider,
        ),
        SendTokensViaSocialActivity(
            contract_provider=contract_provider,
            web3_provider=web3_provider,
        ),
        SendTokensViaAddressActivity(
            network_provider=network_provider,
            web3_provider=web3_provider,
        ),
        ZenithSwapActivity(
            contract_provider=contract_provider,
            web3_provider=web3_provider,
        ),
        FaroswapSwapActivity(
            contract_provider=contract_provider,
            web3_provider=web3_provider,
            network_provider=network_provider
        ),
        OpenFiActivity(
            contract_provider=contract_provider,
            network_provider=network_provider,
            web3_provider=web3_provider,
        )
    ]

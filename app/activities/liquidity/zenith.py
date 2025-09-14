import random
import time
from typing import Optional, List

from web3 import Web3

from app.enums import Token
from app.interfaces import Web3Provider, Activity, ContractProvider
from app.models import Wallet
from app.models.liquidity_config import LiquidityConfig
from app.utils.exception import ActivityError, UnapprovedExpensesError
from app.utils.web3 import send_transaction, wait_for_receipt, get_random_value_with_decimals, check_balance, \
    approve_limit_expenses, send_and_wait_for_receipt

_CONFIGS = [
    LiquidityConfig(
        token0_address=Token.USDC.value,
        token0='USDC',
        token1_address=Token.USDT.value,
        token1='USDT',
    ),
    LiquidityConfig(
        token0_address=Token.USDT.value,
        token0='USDT',
        token1_address=Token.USDC.value,
        token1='USDC',
    )
]


class ZenithLiquidityActivity(Activity):
    _POSITION_MANAGER_ADDRESS: str = "0xF8a1D4FF0f9b9Af7CE58E1fc1833688F3BFd6115"
    # 0xf35fd00480605d5e2869b6bb0f21f7e0c9b111353cb7f851cc19c3314fd3a839
    _FACTORY_ADDRESS: str = "0x7CE5b44F2d05babd29caE68557F52ab051265F01"

    # 0x5674765fd58ccece4e9e52f700c64a3289d2b55122576b16627c1cfb715b58c8

    def __init__(
            self,
            web3_provider: Web3Provider,
            contract_provider: ContractProvider,
            configs: Optional[List[LiquidityConfig]] = None,
    ):
        self.configs = configs or _CONFIGS
        self.web3_provider = web3_provider
        self.contract_provider = contract_provider

    def execute(self, wallet: Wallet) -> str:
        web3 = self.web3_provider.get_web3(wallet=wallet)
        amount0 = get_random_value_with_decimals(0.01, 0.02, decimals=6)
        min_amount0 = int(amount0 * 0.8)
        config: LiquidityConfig = random.choice(self.configs)
        pool_address = self.get_pool_address(
            web3=web3,
            factory_address=self._FACTORY_ADDRESS,
            token0_address=config.token0_address,
            token1_address=config.token1_address,
            fee=500,
        )
        if not pool_address or pool_address == "0x0000000000000000000000000000000000000000":
            raise ActivityError("Pool does not exist for selected token pair")

        current_price = self.get_current_price(
            web3=web3,
            pool_address=pool_address,
            token0_decimals=6,
            token1_decimals=6
        )

        amount1 = int(amount0 * current_price)
        min_amount1 = int(amount1 * 0.8)

        token0_contract, token1_contract = [
            self.contract_provider.get_contract(
                name='erc20',
                web3=web3,
                address=address,
            ) for address in (config.token0_address, config.token1_address)
        ]

        approved0, approved1 = [
            approve_limit_expenses(
                web3=web3,
                token_contract=contract,
                wallet=wallet,
                spender=self._POSITION_MANAGER_ADDRESS,
                amount=amount0
            ) for contract in (token0_contract, token1_contract)
        ]

        if not approved0 or not approved1:
            raise UnapprovedExpensesError()

        check_balance(
            web3=web3,
            address=wallet.address,
            data=[
                (amount0, config.token0, token0_contract),
                (amount1, config.token1, token1_contract),
            ]
        )

        mint_params = {
            "token0": web3.to_checksum_address(config.token0_address),
            "token1": web3.to_checksum_address(config.token1_address),
            "fee": 500,  # 0.05% fee tier
            "tickLower": -887270,
            "tickUpper": 887270,
            "amount0Desired": amount0,
            "amount1Desired": amount1,
            "amount0Min": min_amount0,
            "amount1Min": min_amount1,
            "recipient": web3.to_checksum_address(wallet.address),
            "deadline": int(time.time()) + 600
        }

        position_manager = self.contract_provider.get_contract(
            name='uniswap_position_manager',
            web3=web3,
            address=self._POSITION_MANAGER_ADDRESS
        )
        nonce = web3.eth.get_transaction_count(wallet.address, "pending")
        tx = position_manager.functions.mint(mint_params).build_transaction({
            "from": web3.to_checksum_address(wallet.address),
            "nonce": nonce,
            "gas": 500_000,
            "maxFeePerGas": web3.to_wei(random.uniform(2, 5), "gwei"),
            "maxPriorityFeePerGas": web3.to_wei(random.uniform(1, 1.5), "gwei"),
            "chainId": web3.eth.chain_id
        })

        receipt = send_and_wait_for_receipt(
            web3=web3,
            tx=tx,
            private_key=wallet.credentials.private_key.get_secret_value(),
        )

        if receipt.get("status") == 1:
            return "success"
        else:
            raise ActivityError("liquidity transaction failed")

    def get_current_price(
            self,
            web3: Web3,
            pool_address: str,
            token0_decimals: int = 6,
            token1_decimals: int = 6
    ):
        pool_contract = self.contract_provider.get_contract(
            name='uniswap_pool',
            web3=web3,
            address=pool_address
        )
        slot0 = pool_contract.functions.slot0().call()
        sqrtPriceX96 = slot0[0]
        price = (sqrtPriceX96 / 2 ** 96) ** 2
        adj_price = price * (10 ** (token0_decimals - token1_decimals))
        return adj_price

    def get_pool_address(
            self,
            web3: Web3,
            factory_address: str,
            token0_address: str,
            token1_address: str,
            fee: int = 500
    ):
        factory = self.contract_provider.get_contract(
            name='uniswap_factory',
            web3=web3,
            address=factory_address
        )
        return factory.functions.getPool(token0_address, token1_address, fee).call()

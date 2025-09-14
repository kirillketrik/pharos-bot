import random
import time
from typing import Optional, List

from pydantic import BaseModel

from app.enums import Token
from app.interfaces import Activity, NetworkProvider, ContractProvider, Web3Provider
from app.models import Wallet, SwapConfig
from app.utils.exception import UnsufficientBalanceError, UnapprovedExpensesError, ActivityError
from app.utils.web3 import send_transaction, wait_for_receipt, get_balance, approve_limit_expenses, \
    get_random_value_with_decimals


class FaroswapSwapActivityConfig(BaseModel):
    from_token: Token = Token.USDC
    to_token: Token = Token.USDT
    amount: float = 0.01
    mixswap_router_address: str = "0x3541423f25A1Ca5C98fdBCf478405d3f0aaD1164"


_CONFIGS = [
    SwapConfig(
        from_token_address=Token.USDC.value,
        from_token='USDC',
        to_token_address=Token.USDT.value,
        to_token='USDT',
    ),
    SwapConfig(
        from_token_address=Token.USDT.value,
        from_token='USDT',
        to_token_address=Token.USDC.value,
        to_token='USDC',
    )
]


class FaroswapSwapActivity(Activity):
    _MIXSWAP_ROUTER_ADDRESS: str = "0x3541423f25A1Ca5C98fdBCf478405d3f0aaD1164"

    def __init__(
            self,
            network_provider: NetworkProvider,
            contract_provider: ContractProvider,
            web3_provider: Web3Provider,
            configs: Optional[List[SwapConfig]] = None,
    ):
        self.configs = configs or _CONFIGS
        self.network_provider = network_provider
        self.contract_provider = contract_provider
        self.web3_provider = web3_provider

    def execute(self, wallet: Wallet) -> str:
        web3 = self.web3_provider.get_web3(wallet=wallet)
        config = random.choice(self.configs)
        from_token_address = web3.to_checksum_address(config.from_token_address)
        to_token_address = web3.to_checksum_address(config.to_token_address)
        amount = config.amount or get_random_value_with_decimals(0.01, 0.02, 6)
        from_token_contract = self.contract_provider.get_contract(
            name='erc20',
            web3=web3,
            address=from_token_address
        )
        balance = get_balance(
            web3=web3,
            address=wallet.address,
            contract=from_token_contract
        )

        if balance.balance < amount:
            raise UnsufficientBalanceError(ticker=config.from_token, amount=balance.balance)

        approved = approve_limit_expenses(
            web3=web3,
            wallet=wallet,
            token_contract=from_token_contract,
            spender=self._MIXSWAP_ROUTER_ADDRESS,
            amount=amount,
        )

        if not approved:
            raise UnapprovedExpensesError()

        dodo_route = self._get_dodo_route(
            address=wallet.address,
            amount=amount,
            from_token_address=from_token_address,
            to_token_address=to_token_address,
        )

        if not dodo_route:
            raise ActivityError("failed to get swap route from DODO API")

        swap_data = dodo_route.get("data", {})

        value = swap_data.get("value", 0)
        calldata = swap_data.get("data")
        gas_limit = swap_data.get("gasLimit", 300000)

        if not calldata:
            raise ActivityError("no swap calldata returned from DODO API")

        nonce = web3.eth.get_transaction_count(wallet.address, "pending")
        tx = {
            "to": self._MIXSWAP_ROUTER_ADDRESS,
            "from": wallet.address,
            "data": calldata,
            "value": int(value),
            "gas": int(int(gas_limit) * 1.1),
            "maxFeePerGas": web3.to_wei(1, "gwei"),
            "maxPriorityFeePerGas": web3.to_wei(1, "gwei"),
            "nonce": nonce,
            "chainId": web3.eth.chain_id,
        }

        tx_hash = send_transaction(
            private_key=wallet.credentials.private_key.get_secret_value(),
            web3=web3,
            tx=tx
        )

        receipt = wait_for_receipt(web3=web3, tx_hash=tx_hash)

        if receipt.get("status") == 1:
            return None
        else:
            raise ActivityError("swap transaction failed")

    def _get_dodo_route(
            self,
            address: str,
            amount: int,
            from_token_address: str,
            to_token_address: str,
            retries: int = 3
    ) -> Optional[dict]:
        headers = {
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
            "Origin": "https://faroswap.xyz",
            "Referer": "https://faroswap.xyz/",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "cross-site",
        }

        deadline = int(time.time()) + 600
        url = (
            f"https://api.dodoex.io/route-service/v2/widget/getdodoroute?chainId=688688&deadLine={deadline}"
            f"&apikey=a37546505892e1a952&slippage=3.225&source=dodoV2AndMixWasm&toTokenAddress={to_token_address}"
            f"&fromTokenAddress={from_token_address}&userAddr={address}&estimateGas=true&fromAmount={amount}"
        )

        for attempt in range(retries):
            try:
                result = self.network_provider.send_request(
                    method="GET",
                    url=url,
                    headers=headers,
                )
                if result.get("status") != 200:
                    err_msg = result.get("data", "Quote Not Available")
                    raise ValueError(err_msg)
                return result
            except Exception:
                if attempt < retries - 1:
                    time.sleep(3)
                    continue
                return None
        return None

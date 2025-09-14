from __future__ import annotations

import random
import time
from typing import Optional, List

from eth_abi.abi import encode
from web3 import Web3

from app.enums import Token
from app.interfaces import Activity, ContractProvider, Web3Provider
from app.models import Wallet, SwapConfig
from app.utils.exception import (
    UnapprovedExpensesError, ActivityError
)
from app.utils.web3 import (
    send_and_wait_for_receipt,
    approve_limit_expenses,
    get_phrs_random_value,
)

_CONFIGS = [
    SwapConfig(
        from_token_address=Token.WHPRS.value,
        from_token='PHRS',
        to_token_address=Token.USDC.value,
        to_token='USDC',
    ),
    SwapConfig(
        from_token_address=Token.WHPRS.value,
        from_token='PHRS',
        to_token_address=Token.USDT.value,
        to_token='USDT',
    )
]


class ZenithSwapActivity(Activity):
    _SWAP_ROUTER_ADDRESS: str = Web3.to_checksum_address("0x1A4DE519154Ae51200b0Ad7c90F7faC75547888a")

    def __init__(
            self,
            contract_provider: ContractProvider,
            web3_provider: Web3Provider,
            configs: Optional[List[SwapConfig]] = None,
    ):
        self.contract_provider = contract_provider
        self.web3_provider = web3_provider
        self.configs = configs or _CONFIGS

    def execute(self, wallet: Wallet) -> str:
        web3: Web3 = self.web3_provider.get_web3(wallet)
        config: SwapConfig = random.choice(self.configs)

        from_token_address = web3.to_checksum_address(config.from_token_address)
        to_token_address = web3.to_checksum_address(config.to_token_address)
        from_token_contract = self.contract_provider.get_contract(
            name='erc20', web3=web3, address=from_token_address
        )

        amount = config.amount or get_phrs_random_value(
            min_value=0.0001,
            max_value=0.0002,
        )

        # Approve the swap router to spend the tokens
        approved = approve_limit_expenses(
            web3=web3,
            wallet=wallet,
            token_contract=from_token_contract,
            spender=self._SWAP_ROUTER_ADDRESS,
            amount=amount
        )

        if not approved:
            raise UnapprovedExpensesError(f"Failed to approve {config.from_token} for swapping.")

        # Get the swap router contract
        swap_contract = self.contract_provider.get_contract(
            name='zenith_swap', web3=web3, address=self._SWAP_ROUTER_ADDRESS
        )

        # Prepare encoded calldata for the multicall
        encoded_data = encode(
            ["address", "address", "uint256", "address", "uint256", "uint256", "uint256"],
            [
                from_token_address,
                to_token_address,
                500,  # Example parameter; adjust as needed
                wallet.address,
                amount,
                0,  # Example parameter; adjust as needed
                0  # Example parameter; adjust as needed
            ]
        )

        # Prepend the function selector for 'multicall' (assuming first 4 bytes)
        multicall_data = [b'\x04\xe4\x5a\xaf' + encoded_data]

        # Set a deadline 5 minutes from now
        deadline = int(time.time()) + 300

        # Get the current nonce
        nonce = web3.eth.get_transaction_count(wallet.address, "pending")

        tx = swap_contract.functions.multicall(deadline, multicall_data).build_transaction({
            "from": wallet.address,
            "value": amount,
            "nonce": nonce,
            "gas": 300000,
            "maxFeePerGas": web3.to_wei(random.uniform(2, 5), "gwei"),
            "maxPriorityFeePerGas": web3.to_wei(random.uniform(1, 1.5), "gwei"),
            "chainId": web3.eth.chain_id
        })

        # Wait for the transaction receipt
        receipt = send_and_wait_for_receipt(
            web3=web3,
            tx=tx,
            private_key=wallet.credentials.private_key.get_secret_value()
        )

        # Check the transaction status
        if receipt.get('status', 0) == 1:
            tx_hash = receipt.get("transactionHash")
            success_message = f"Swap transaction successful. TX Hash: {tx_hash}"
            return success_message
        else:
            raise ActivityError(f"Swap transaction failed. Receipt: {receipt}")

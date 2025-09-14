from __future__ import annotations

import logging
import random
from typing import Optional

from pydantic import BaseModel
from web3.contract import Contract
from web3.exceptions import ContractLogicError, TransactionNotFound

from app.interfaces import Activity, ContractProvider, Web3Provider, NetworkProvider
from app.models import Wallet
from app.utils.exception import ActivityError
from app.utils.web3 import send_and_wait_for_receipt, get_random_value_with_decimals

log = logging.getLogger(__name__)


class OpenFiConfig(BaseModel):
    """Configuration for OpenFi operations."""
    contract_address: str = "0x974828e18bff1e71780f9be19d0dff4fe1f61fca"
    min_amount: float = 0.0000001  # PHRS minimum amount
    max_amount: float = 0.0000005   # PHRS maximum amount
    gas_limit: int = 500_000
    gas_price_gwei: int = 1


class OpenFiActivity(Activity):
    """
    OpenFi Activity implementation for Pharos Network.
    
    This activity performs OpenFi operations based on the transaction:
    0x4fcca9c6b38ff02e6ce3c701808c1bdf9d64aaf6987e49a5d3b1c31caf79d9a8
    
    The activity handles:
    1. Native token deposit to OpenFi contract
    2. Transaction confirmation and error handling
    """

    def __init__(
        self,
        contract_provider: ContractProvider,
        web3_provider: Web3Provider,
        network_provider: NetworkProvider,
        config: Optional[OpenFiConfig] = None,
    ):
        self._contract = contract_provider
        self._w3p = web3_provider
        self._net = network_provider
        self._config = config or OpenFiConfig()

    def execute(self, wallet: Wallet) -> str:
        """
        Execute OpenFi activity for the given wallet.
        
        Args:
            wallet: The wallet to execute the activity with
            
        Returns:
            str: Success message with transaction details
            
        Raises:
            ActivityError: If the activity fails
        """
        web3 = self._w3p.get_web3(wallet=wallet)

        # Generate random amount for the operation
        amount_wei = get_random_value_with_decimals(
            self._config.min_amount, 
            self._config.max_amount, 
            18  # PHRS has 18 decimals (native token)
        )
        amount_display = amount_wei / (10 ** 18)

        log.info(f"Executing OpenFi deposit activity for {wallet.address} with amount {amount_display} PHRS")

        try:
            # Get OpenFi contract
            openfi_contract: Contract = self._contract.get_contract(
                web3=web3, 
                address=self._config.contract_address, 
                name="openfi"
            )

            nonce = web3.eth.get_transaction_count(wallet.address)

            # Build transaction for OpenFi operation
            # depositETH function parameters:
            # - First argument: 0x0000000000000000000000000000000000000000 (always)
            # - onBehalfOf: wallet address
            # - referralCode: 0 (always)
            zero_address = "0x0000000000000000000000000000000000000000"
            tx_function = openfi_contract.functions.depositETH(
                zero_address,
                wallet.address,
                0  # referralCode
            )
            
            # Estimate gas
            tx_params = {
                'from': wallet.address,
                'nonce': nonce,
                'value': amount_wei  # Send native token value
            }
            
            estimated_gas = tx_function.estimate_gas(tx_params)
            gas_limit = max(int(estimated_gas * 1.2), self._config.gas_limit)  # Add 20% buffer, minimum from config

            # Build the final transaction
            tx = tx_function.build_transaction({
                **tx_params,
                'gas': gas_limit,
                'maxFeePerGas': web3.to_wei(self._config.gas_price_gwei, "gwei"),
                'maxPriorityFeePerGas': web3.to_wei(1, "gwei"),
            })

        except ContractLogicError as e:
            raise ActivityError(f"OpenFi transaction would revert: {e}")
        except Exception as e:
            raise ActivityError(f"Error building OpenFi transaction: {e}")

        try:
            # Send transaction and wait for receipt
            receipt = send_and_wait_for_receipt(
                web3=web3, 
                tx=tx, 
                private_key=wallet.credentials.private_key.get_secret_value()
            )

            if receipt.get('status') == 1:
                tx_hash = receipt['transactionHash'].hex()
                log.info(f"OpenFi deposit operation successful for {wallet.address}: {tx_hash}")
                return f"OpenFi deposit operation completed successfully. Amount: {amount_display} PHRS. Tx: {tx_hash}"
            else:
                raise ActivityError(f"OpenFi transaction failed. Receipt status: {receipt.get('status')}")

        except TransactionNotFound:
            raise ActivityError("OpenFi transaction not found on the network")
        except ContractLogicError as e:
            raise ActivityError(f"OpenFi transaction reverted: {e}")
        except Exception as e:
            raise ActivityError(f"Error sending or confirming OpenFi transaction: {e}")

    def get_status(self, wallet: Wallet) -> dict:
        """
        Get OpenFi status for the wallet.
        
        Args:
            wallet: The wallet to check status for
            
        Returns:
            dict: Status information
        """
        try:
            web3 = self._w3p.get_web3(wallet=wallet)
            openfi_contract: Contract = self._contract.get_contract(
                web3=web3, 
                address=self._config.contract_address, 
                name="openfi"
            )

            # Get native token balance from the contract
            balance = openfi_contract.functions.balanceOf(wallet.address).call()
            
            return {
                "wallet": wallet.address,
                "balance": balance,
                "balance_display": balance / (10 ** 18),  # PHRS has 18 decimals
                "status": "active" if balance > 0 else "inactive"
            }

        except Exception as e:
            log.error(f"Error getting OpenFi status for {wallet.address}: {e}")
            return {
                "wallet": wallet.address,
                "error": str(e),
                "status": "error"
            }

from __future__ import annotations

import random
import secrets
import time

from eth_account import Account
from web3 import Web3

from app.interfaces import Activity, NetworkProvider, Web3Provider
from app.models import Wallet
from app.utils.exception import UnsufficientBalanceError, ActivityError
from app.utils.web3 import (
    get_balance,
    send_and_wait_for_receipt,
    get_phrs_random_value
)


class SendTokensViaAddressActivity(Activity):
    _BASE_API: str = "https://api.pharosnetwork.xyz"
    _TASK_ID: int = 103

    def __init__(
            self,
            network_provider: NetworkProvider,
            web3_provider: Web3Provider,
    ):
        self._net = network_provider
        self._w3p = web3_provider

    @staticmethod
    def generate_random_receiver() -> str:
        key = secrets.token_bytes(32)
        return Account.from_key(key).address

    def verify_transaction(
            self,
            wallet: Wallet,
            tx_hash: str,
            retries: int = 3,
    ) -> bool:
        data = {
            "address": wallet.address,
            "task_id": self._TASK_ID,
            "tx_hash": tx_hash
        }
        headers = {
            "Authorization": f"Bearer {wallet.credentials.jwt_token.get_secret_value()}",
        }
        result = None
        for attempt in range(retries):
            result = self._net.send_request(
                method="POST",
                url=f"{self._BASE_API}/task/verify",
                wallet=wallet,
                headers=headers,
                json=data,
                timeout=10
            )

            if result and result.get("code") == 0:
                return True
            else:
                time.sleep(5)  # Wait before retrying

        raise ActivityError(f"Transaction was not verified after {retries} attempts: {result}")

    def execute(self, wallet: Wallet) -> str:
        web3: Web3 = self._w3p.get_web3(wallet)
        balance = get_balance(web3=web3, address=wallet.address)
        value = get_phrs_random_value()

        if balance.balance < value:
            raise UnsufficientBalanceError(ticker="PHRS", amount=balance.balance)

        receiver = self.generate_random_receiver()

        nonce = web3.eth.get_transaction_count(wallet.address, "pending")
        max_priority_fee = web3.to_wei(random.uniform(1, 1.5), "gwei")
        max_fee = web3.to_wei(random.uniform(2, 5), "gwei")

        tx = {
            "to": receiver,
            "value": value,
            "gas": 21000,
            "nonce": nonce,
            "maxFeePerGas": int(max_fee),
            "maxPriorityFeePerGas": int(max_priority_fee),
            "chainId": web3.eth.chain_id,
        }

        receipt = send_and_wait_for_receipt(
            web3=web3,
            tx=tx,
            private_key=wallet.credentials.private_key.get_secret_value(),
        )

        if receipt.get("status") == 1:
            tx_hash = receipt.get("transactionHash")
            verified = self.verify_transaction(
                wallet=wallet,
                tx_hash=receipt.get,
            )
            if verified:
                success_message = f"transaction {tx_hash} successfully verified and completed."
                return success_message
            else:
                raise ActivityError("Transaction was not verified.")
        else:
            raise ActivityError("Transaction failed.")

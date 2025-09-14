from __future__ import annotations

import logging
import secrets
import time
from typing import Optional

from pydantic import BaseModel

from app.interfaces import (
    Activity,
    ContractProvider,
    NameGenerator,
    Web3Provider,
)
from app.models.wallet import Wallet
from app.utils.exception import (
    UnsufficientBalanceError, ActivityError,
)
from app.utils.web3 import get_balance, send_and_wait_for_receipt

log = logging.getLogger(__name__)


# --------------------------------------------------------------------------- #
#  Pharos Identity registration                                               #
# --------------------------------------------------------------------------- #


class PharosIdentityActivityConfig(BaseModel):
    controller_address: str = "0x51be1ef20a1fd5179419738fc71d95a8b6f8a175"
    resolver_address: str = "0x9a43dcA1C3BB268546b98eb2AB1401bFc5b58505"
    duration: int = 30  # days
    tx_timeout: Optional[int] = 120  # seconds to wait for tx receipt


class PharosIdentityActivity(Activity):
    """
    Registers a fresh *.phrs name for the supplied wallet.

    Workflow:
        1. Make a commitment transaction.
        2. Wait ~60 s.
        3. Send the register transaction.

    Failure raises PharosIdentityError or UnsufficientBalanceError.
    """

    def __init__(
            self,
            config: PharosIdentityActivityConfig,
            name_generator: NameGenerator,
            contract_provider: ContractProvider,
            web3_provider: Web3Provider,
    ) -> None:
        self._name_generator = name_generator
        self._contract_provider = contract_provider
        self._web3_provider = web3_provider

        self._controller_address = config.controller_address
        self._resolver_address = config.resolver_address
        self._duration_sec = config.duration * 24 * 60 * 60  # convert to seconds
        self._tx_timeout = config.tx_timeout or 120

    # ------------------------------------------------------------------ Activity

    def execute(self, wallet: Wallet) -> str:  # noqa: D401
        """
        Register a *.phrs name for ``wallet``.

        Returns
        -------
        str
            `<name>.phrs registered`
        """
        web3 = self._web3_provider.get_web3(wallet=wallet)

        controller = self._contract_provider.get_contract(
            name="pharos_identity_controller",  # fixed typo: contoller → controller
            web3=web3,
            address=self._controller_address,
        )

        # --- Check balance -------------------------------------------------- #
        balance = get_balance(web3=web3, address=wallet.address)
        name = self._name_generator.get_name()

        price = controller.functions.rentPrice(name, self._duration_sec).call()
        total_cost_wei = price[0] + price[1]
        total_cost_phrs = web3.from_wei(total_cost_wei, "ether")

        if balance.balance < total_cost_phrs:
            raise UnsufficientBalanceError(ticker="PHRS", amount=balance.balance)

        # --- Commitment ----------------------------------------------------- #
        secret = web3.to_hex(secrets.token_bytes(32))
        commitment = controller.functions.makeCommitment(
            name,
            wallet.address,
            self._duration_sec,
            secret,
            self._resolver_address,
            [],
            False,
            0,
        ).call()

        nonce = web3.eth.get_transaction_count(wallet.address)
        commit_tx = controller.functions.commit(commitment).build_transaction(
            {
                "from": wallet.address,
                "nonce": nonce,
                "gas": 300_000,
                "maxFeePerGas": web3.to_wei("20", "gwei"),
                "maxPriorityFeePerGas": web3.to_wei("2", "gwei"),
            }
        )

        commit_receipt = send_and_wait_for_receipt(
            web3=web3,
            tx=commit_tx,
            private_key=wallet.credentials.private_key.get_secret_value(),
            timeout=self._tx_timeout,
        )

        if commit_receipt.get("status") != 1:
            raise ActivityError("commitment transaction failed")

        # --- Register ------------------------------------------------------- #
        time.sleep(60)  # ENS-like commitment delay

        nonce = web3.eth.get_transaction_count(wallet.address)
        register_tx = controller.functions.register(
            name,
            wallet.address,
            self._duration_sec,
            secret,
            self._resolver_address,
            [],
            False,
            0,
        ).build_transaction(
            {
                "from": wallet.address,
                "value": total_cost_wei,
                "nonce": nonce,
                "gas": 500_000,
                "maxFeePerGas": web3.to_wei("20", "gwei"),
                "maxPriorityFeePerGas": web3.to_wei("2", "gwei"),
            }
        )

        register_receipt = send_and_wait_for_receipt(
            web3=web3,
            tx=register_tx,
            private_key=wallet.credentials.private_key.get_secret_value(),
            timeout=self._tx_timeout,
        )

        if register_receipt.get("status") == 1:
            return f"{name}.phrs registered"

        raise ActivityError("register transaction failed")

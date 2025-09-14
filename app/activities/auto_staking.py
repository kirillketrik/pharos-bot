import random
from typing import List, Optional

from eth_abi import encode
from eth_utils import keccak
from pydantic import BaseModel
from web3 import Web3

from app.interfaces import Activity, ContractProvider, Web3Provider
from app.models import Wallet
from app.utils.exception import ActivityError
from app.utils.web3 import approve_limit_expenses, send_and_wait_for_receipt


class StakingConfig(BaseModel):
    vault_address: str
    token_address: str
    min_amount: float = 0.01
    max_amount: float = 0.015
    ticker: str
    vault_name: str

    @property
    def amount(self) -> int:
        min_amount = int(self.min_amount * (10 ** 6))
        max_amount = int(self.max_amount * (10 ** 6))
        return random.randint(min_amount, max_amount)


_CONFIGS: list[StakingConfig] = [
    # USDT Vault
    StakingConfig(
        vault_address="0xA1538E3A13D2A5b460F1b6e87b493962FC791959",
        token_address="0xD4071393f8716661958F766DF660033b3d35fD29",
        ticker='USDT',
        vault_name='USDT Vault',
    ),
    # USDC Vault
    StakingConfig(
        vault_address="0xC6858c1C7047cEc35355Feb2a5Eb7bd1E051dDDf",
        token_address="0x72df0bcd7276f2dFbAc900D1CE63c272C4BCcCED",
        ticker='USDC',
        vault_name='USDC Vault',
    ),
    # # MockUSD Vault C
    # StakingConfig(
    #     vault_address="0x497304Da604ab9FD0831542DcbC6aE38b6d34aA2",
    #     token_address="0x7F5e05460F927Ee351005534423917976F92495e",
    #     ticker='MockUSD',
    #     vault_name='MockUSD Vault C'
    # ),
    # # MockUSD Vault B
    # StakingConfig(
    #     vault_address="0x2b56aA12e046bbBe69DbDb8F282A71CAb360dFca",
    #     token_address="0x7F5e05460F927Ee351005534423917976F92495e",
    #     ticker='MockUSD',
    #     vault_name='MockUSD Vault B'
    # ),
    # # MockUSD Vault A
    # StakingConfig(
    #     vault_address="0xF7063aDA8537Bfc1AD01C59Dc4317f18dad45C4C",
    #     token_address="0x7F5e05460F927Ee351005534423917976F92495e",
    #     ticker='MockUSD',
    #     vault_name='MockUSD Vault A'
    # ),
    # # MockUSD Vault
    # StakingConfig(
    #     vault_address="0xf1cf5d79be4682d50f7a60a047eaca9bd351ff8e",
    #     token_address="0x7F5e05460F927Ee351005534423917976F92495e",
    #     ticker='MockUSD',
    #     vault_name='MockUSD Vault'
    # )
]


class AutoStakingActivity(Activity):
    _MULTICALL_ADDRESS = "0x11cd3700b310339003641fdce57c1f9bd21ae015"

    def __init__(
            self,
            contract_provider: ContractProvider,
            web3_provider: Web3Provider,
            configs: Optional[List[StakingConfig]] = None
    ):
        self._contract = contract_provider
        self._w3p = web3_provider
        self._configs = configs or _CONFIGS

    def execute(self, wallet: Wallet) -> str:
        web3 = self._w3p.get_web3(wallet=wallet)
        config: StakingConfig = random.choice(self._configs)
        amount = config.amount

        token_contract = self._contract.get_contract(
            address=config.token_address,
            name='erc20',
            web3=web3
        )
        multicall_contract = self._contract.get_contract(
            address=self._MULTICALL_ADDRESS,
            name='autostaking_multicall',
            web3=web3
        )
        approved = approve_limit_expenses(
            web3=web3,
            wallet=wallet,
            token_contract=token_contract,
            spender=self._MULTICALL_ADDRESS,
            amount=amount
        )

        if not approved:
            raise ActivityError('token approval failed')

        multicall_calldata = self._encode_deposit_to_vault(
            vault_address=config.vault_address,
            amount_wei=amount,
            receiver=wallet.address
        )
        nonce = web3.eth.get_transaction_count(wallet.address)
        tx = multicall_contract.functions.multicall(
            [multicall_calldata]
        ).build_transaction({
            'from': wallet.address,
            'nonce': nonce,
            'gas': 200_000,
            'gasPrice': web3.to_wei(1, 'gwei'),
        })
        receipt = send_and_wait_for_receipt(
            web3=web3,
            tx=tx,
            private_key=wallet.credentials.private_key.get_secret_value()
        )
        if receipt.get('status') == 1:
            return f'stake {round(amount / (10 ** 6), 3)} {config.ticker} to {config.vault_name}'
        raise ActivityError('transaction failed')

    @staticmethod
    def _encode_deposit_to_vault(vault_address: str, amount_wei: int, receiver: str):
        selector = keccak(text="depositToVault(address,uint256,address)")[:4]
        params = encode(
            ['address', 'uint256', 'address'],
            [Web3.to_checksum_address(vault_address), int(amount_wei), Web3.to_checksum_address(receiver)]
        )
        return selector + params

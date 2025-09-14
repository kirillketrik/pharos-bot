from app.enums import Token
from app.interfaces import Activity, ContractProvider, Web3Provider
from app.models import Wallet
from app.utils.web3 import get_balance


class BalanceActivity(Activity):
    def __init__(
            self,
            contract_provider: ContractProvider,
            web3_provider: Web3Provider,
    ):
        self.contract_provider = contract_provider
        self.web3_provider = web3_provider

    def execute(self, wallet: Wallet) -> str:
        web3 = self.web3_provider.get_web3(wallet=wallet)
        usdt_contract = self.contract_provider.get_contract(
            name='erc20', web3=web3, address=Token.USDT
        )
        usdc_contract = self.contract_provider.get_contract(
            name='erc20', web3=web3, address=Token.USDC
        )
        usdt = get_balance(web3=web3, address=wallet.address, contract=usdt_contract)
        usdc = get_balance(web3=web3, address=wallet.address, contract=usdc_contract)
        phrs = get_balance(web3=web3, address=wallet.address)
        return f"{usdt.balance} USDT, {usdc.balance} USDC, {phrs.balance} PHRS"

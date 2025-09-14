from app.interfaces import Activity, ContractProvider, Web3Provider
from app.models import Wallet
from app.utils.exception import ActivityError
from app.utils.web3 import send_and_wait_for_receipt, get_phrs_random_value


class SendTokensViaSocialActivity(Activity):
    def __init__(
            self,
            contract_provider: ContractProvider,
            web3_provider: Web3Provider,
    ):
        self._contract = contract_provider
        self._w3p = web3_provider

    def execute(self, wallet: Wallet) -> str:
        web3 = self._w3p.get_web3(wallet=wallet)
        contract = self._contract.get_contract(
            name='primus_tip',
            web3=web3,
            address='0xd17512b7ec12880bd94eca9d774089ff89805f02'
        )
        value = get_phrs_random_value()
        nonce = web3.eth.get_transaction_count(wallet.address)
        tip_tx = contract.functions.tip(
            (1, '0x0000000000000000000000000000000000000000'),
            ('x', wallet.social.twitter, value, ())
        ).build_transaction({
            'from': wallet.address,
            'value': value,
            "gas": 300_000,
            "nonce": nonce,
            "maxFeePerGas": web3.to_wei("20", "gwei"),
            "maxPriorityFeePerGas": web3.to_wei("2", "gwei"),
        })

        tip_receipt = send_and_wait_for_receipt(
            web3=web3,
            tx=tip_tx,
            private_key=wallet.credentials.private_key.get_secret_value(),
            timeout=300,
        )

        if tip_receipt.get('status') == 1:
            tx_hash = tip_receipt.get('transactionHash')
            return f'success, tx hash: {tx_hash.hex()}'
        raise ActivityError('Failed to send tip')

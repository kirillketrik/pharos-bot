import random
from typing import List

from pydantic import BaseModel
from web3.contract import Contract
from web3.exceptions import ContractLogicError, TransactionNotFound

from app.interfaces import Activity, ContractProvider, Web3Provider, NetworkProvider
from app.models import Wallet
from app.utils.exception import ActivityError
from app.utils.web3 import send_and_wait_for_receipt, approve_limit_expenses, get_random_value_with_decimals


class TradeConfig(BaseModel):
    pair_index: int
    pair_name: str
    ticker: str


# Ваши пары, токены и контракты
_PAIRS: List[TradeConfig] = [
    TradeConfig(
        pair_index=0, pair_name="BTC_USDT", ticker="BTC"
    ),
    TradeConfig(
        pair_index=10, pair_name="SOL_USDT", ticker="SOL"
    ),
]


class BrokexActivity(Activity):
    _FAUCET_ROUTER_ADDRESS = "0x50576285BD33261DEe1aD99BF766CD8249520a58"
    _TRADE_ROUTER_ADDRESS = "0xde897635870b3dd2e097c09f1cd08841dbc3976a"
    _TOKEN_ADDRESS = "0x78ac5e2d8a78a8b8e6d10c7b7274b03c10c91cef"
    _GAS_PRICE_GWEI = 1  # Using 1 Gwei as a base, can be adjusted

    def __init__(
            self,
            contract_provider: ContractProvider,
            web3_provider: Web3Provider,
            network_provider: NetworkProvider,
    ):
        self._contract = contract_provider
        self._w3p = web3_provider
        self._net = network_provider

    def execute(self, wallet: Wallet) -> str:
        try:
            web3 = self._w3p.get_web3(wallet=wallet)
        except Exception as e:
            raise ActivityError(f"Failed to get Web3 instance: {e}")

        config: TradeConfig = random.choice(_PAIRS)
        is_long = random.choice([True, False])

        amount_usdt = get_random_value_with_decimals(10, 15, 6)
        amount_display = amount_usdt / (10 ** 6)

        try:
            token_contract: Contract = self._contract.get_contract(
                web3=web3, address=self._TOKEN_ADDRESS, name="erc20"
            )
            approved = approve_limit_expenses(
                web3=web3,
                wallet=wallet,
                token_contract=token_contract,
                spender=self._TRADE_ROUTER_ADDRESS,
                amount=amount_usdt
            )
            if not approved:
                raise ActivityError("USDT Approve failed or was rejected.")
        except Exception as e:
            raise ActivityError(f"Error during USDT approval: {e}")

        try:
            router: Contract = self._contract.get_contract(
                web3=web3, address=self._TRADE_ROUTER_ADDRESS, name="brokex_router"
            )
            nonce = web3.eth.get_transaction_count(wallet.address)
            proof = self._get_proof(pair_index=config.pair_index, wallet=wallet)

            if not proof or not proof.startswith('0x'):
                raise ActivityError("Failed to get a valid proof from the oracle.")

            # Формируем объект функции (не билдим транзакцию)
            fn = router.functions.openPosition(
                config.pair_index,
                proof,
                is_long,
                1,
                amount_usdt,
                0,
                0
            )

            # Параметры для оценки газа
            tx_params = {
                'from': wallet.address,
                'nonce': nonce,
                'value': 0
            }
            # Оцениваем gas limit: estimate_gas возвращает int
            estimated_gas = fn.estimate_gas(tx_params)

        except ContractLogicError as e:
            raise ActivityError(f"Gas estimation failed: {e}")
            # Добавляем запас 20%
        try:
            gas_limit = int(estimated_gas * 1.2)

            # Теперь уже билдим транзакцию с рассчитанным gas_limit
            tx = fn.build_transaction({
                **tx_params,
                'gas': gas_limit,
            })

        except ContractLogicError as e:
            raise ActivityError(f"Transaction would revert: {e}")
        except Exception as e:
            raise ActivityError(f"Error building transaction with gas estimation: {e}")

        try:
            receipt = send_and_wait_for_receipt(
                web3=web3, tx=tx, private_key=wallet.credentials.private_key.get_secret_value()
            )
            if receipt.get('status') == 1:
                pos = 'Long' if is_long else "Short"
                return f"Trade {pos} {config.pair_name} {amount_display} USDT successfully opened."
            else:
                raise ActivityError(f"Trade transaction failed. Receipt status: {receipt.get('status')}")
        except TransactionNotFound:
            raise ActivityError("Trade transaction not found on the network.")
        except ContractLogicError as e:
            raise ActivityError(f"Trade transaction reverted: {e}")
        except Exception as e:
            raise ActivityError(f"Error sending or confirming trade transaction: {e}")

    def execute_faucet(self, wallet: Wallet) -> str:
        try:
            web3 = self._w3p.get_web3(wallet=wallet)
        except Exception as e:
            raise ActivityError(f"Failed to get Web3 instance for faucet: {e}")

        try:
            faucet_contract: Contract = self._contract.get_contract(
                web3=web3, address=self._FAUCET_ROUTER_ADDRESS, name="faucet"
                # Assuming 'faucet' is the correct name for the faucet contract
            )
            # Check if claimed using the correct contract function
            has_claimed = faucet_contract.functions.hasClaimed(wallet.address).call()
            if has_claimed:
                return "Already claimed USDT faucet."

            # Claim the faucet tokens
            nonce = web3.eth.get_transaction_count(wallet.address)
            tx = faucet_contract.functions.claim().build_transaction({
                "from": wallet.address,
                "nonce": nonce,
                "gas": 200000,  # Standard gas limit for simple calls
                "gasPrice": web3.to_wei(1, "gwei"),
            })

            receipt = send_and_wait_for_receipt(
                web3=web3, tx=tx, private_key=wallet.credentials.private_key.get_secret_value()
            )

            if receipt.get('status') == 1:
                return f"USDT faucet claimed! Tx: {receipt['transactionHash'].hex()}"
            else:
                raise ActivityError(f"Faucet claim transaction failed. Receipt status: {receipt.get('status')}")
        except TransactionNotFound:
            raise ActivityError("Faucet claim transaction not found on the network.")
        except ContractLogicError as e:
            raise ActivityError(f"Faucet claim transaction reverted: {e}")
        except Exception as e:
            raise ActivityError(f"Error executing faucet claim: {e}")

    def _get_proof(self, pair_index: int, wallet: Wallet) -> str:
        """
        Fetches the proof for a given pair index from the Proof Oracle service.
        Includes Referer header for potential tracking or security checks by the oracle service.
        """
        try:
            response = self._net.send_request(
                method='GET',
                url=f'https://proofcrypto-production.up.railway.app/proof?pairs={pair_index}',
                headers={
                    'Referer': 'https://app.brokex.trade/'
                },
                wallet=wallet
            )
            proof = response.get('proof') if response else None
            if not proof or not isinstance(proof, str) or not proof.startswith('0x'):
                raise ValueError("Invalid or missing 'proof' in oracle response.")
            return proof
        except Exception as e:
            raise ActivityError(f"Failed to retrieve proof for pair index {pair_index}: {e}")

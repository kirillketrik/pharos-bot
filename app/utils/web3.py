import random
import time
from typing import Optional

from eth_account.types import TransactionDictType
from web3 import Web3
from web3.contract import Contract
from web3.exceptions import TransactionNotFound, Web3RPCError, TimeExhausted
from web3.types import TxReceipt

from app.models.wallet import Wallet  # Если нужен FarmAccount, адаптируйте (см. ниже)
from app.models.balance import Balance
from app.utils.exception import UnsufficientBalanceError


# ==== TRANSACTION SENDING + WAITING ====

def get_phrs_random_value(
        min_value: float = 0.000_000_1,
        max_value: float = 0.000_001
) -> int:
    min_val = Web3.to_wei(min_value, unit='ether')
    max_val = Web3.to_wei(max_value, unit='ether')
    rnd_value = random.randint(min_val, max_val)
    return rnd_value


def get_random_value_with_decimals(
        min_value: float,
        max_value: float,
        decimals: int
) -> int:
    multi = 10 ** decimals
    min_val = int(min_value * multi)
    max_val = int(max_value * multi)
    return random.randint(min_val, max_val)


def send_and_wait_for_receipt(
        web3: Web3,
        tx: TransactionDictType,
        private_key: str,
        timeout: int = 300,
        send_retries: int = 2,
        receipt_retries: int = 2,
) -> TxReceipt:
    """
    Отправляет транзакцию и ждет receipt. Повторяет попытки в случае send_tokens/wait ошибок.
    """
    tx_hash = send_transaction(
        private_key=private_key,
        web3=web3,
        tx=tx,
        retries=send_retries
    )
    if not tx_hash:
        return {}
    return wait_for_receipt(
        web3=web3,
        tx_hash=tx_hash,
        retries=receipt_retries,
        timeout=timeout
    )


def send_transaction(
        private_key: str,
        web3: Web3,
        tx: dict,
        retries: int = 2
) -> Optional[str]:
    """
    Подписывает и отправляет raw-транзакцию, с небольшими retry при временных ошибках.
    """
    for attempt in range(retries):
        try:
            signed_tx = web3.eth.account.sign_transaction(tx, private_key)
            raw_tx = web3.eth.send_raw_transaction(signed_tx.raw_transaction)
            return web3.to_hex(raw_tx)
        except Exception as e:
            if attempt == retries - 1:
                return None
            time.sleep(2 ** attempt)
    return None


def wait_for_receipt(
        web3: Web3,
        tx_hash: str,
        retries: int = 2,
        timeout: int = 300
) -> TxReceipt:
    """
    Ждет receipt транзакции с увеличивающимися таймаутами и retry по RPC-ошибкам.
    """
    for attempt in range(retries):
        try:
            receipt = web3.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout)
            return receipt
        except (TransactionNotFound, Web3RPCError, TimeExhausted):
            if attempt == retries - 1:
                return {}
            time.sleep(2 ** attempt)
    return {}


# ==== ERC20 Approve Universal ====

def approve_limit_expenses(
        web3: Web3,
        wallet: Wallet,  # или FarmAccount, смотря что у вас
        token_contract: Contract,
        spender: str,
        amount: float,
        min_allowance: float = 1
) -> bool:
    """
    Даёт максимальный approve для токена, если allowance уже не достаточен.
    amount - в человекочитаемом формате (например 0.5 USDT)
    min_allowance - доля, при которой считается что allowance достаточен (например 0.99 для 99%)
    """
    decimals = token_contract.functions.decimals().call()
    amount_wei = int(amount * (10 ** decimals))
    address = web3.to_checksum_address(wallet.address)
    spender = web3.to_checksum_address(spender)
    allowance = token_contract.functions.allowance(address, spender).call()

    if allowance >= amount_wei * min_allowance:
        return True

    approve_tx = token_contract.functions.approve(spender, 2 ** 256 - 1)
    gas = approve_tx.estimate_gas({"from": address})
    nonce = web3.eth.get_transaction_count(address, "pending")

    tx = approve_tx.build_transaction({
        "from": address,
        "gas": int(gas * 1.15),
        "maxFeePerGas": web3.to_wei(2, "gwei"),
        "maxPriorityFeePerGas": web3.to_wei(1, "gwei"),
        "nonce": nonce,
        "chainId": web3.eth.chain_id,
    })

    receipt = send_and_wait_for_receipt(
        web3=web3,
        tx=tx,
        private_key=wallet.credentials.private_key.get_secret_value()
    )
    return receipt is not None and receipt.get('status', 0) == 1


# ==== BALANCE UNIVERSAL ====

def get_balance(
        web3: Web3,
        address: str,
        contract: Optional[Contract] = None,
) -> Balance:
    """
    Если contract не задан - возвращает баланс ETH.
    Иначе возвращает баланс токена согласно contract.balanceOf(address).
    """
    if contract is None:
        return Balance(
            amount=web3.eth.get_balance(address),
            decimals=18
        )
    amount = contract.functions.balanceOf(address).call()
    decimals = contract.functions.decimals().call()
    return Balance(
        amount=amount,
        decimals=decimals,
    )


def check_balance(
        web3: Web3,
        address: str,
        data: list[tuple[int, str, Contract]]
) -> None:
    for amount, ticker, contract in data:
        balance = get_balance(
            web3=web3,
            address=address,
            contract=contract
        )

        if balance is None or balance.amount < amount:
            raise UnsufficientBalanceError(ticker=ticker, amount=balance.amount)

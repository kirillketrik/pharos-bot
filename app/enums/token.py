from enum import StrEnum

from web3 import Web3


class Token(StrEnum):
    WHPRS = Web3.to_checksum_address('0x76aaaDA469D23216bE5f7C596fA25F282Ff9b364')
    USDC = Web3.to_checksum_address('0x72df0bcd7276f2dFbAc900D1CE63c272C4BCcCED')
    USDT = Web3.to_checksum_address('0xD4071393f8716661958F766DF660033b3d35fD29')

    def __str__(self):
        return self.value

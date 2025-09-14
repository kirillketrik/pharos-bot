from enum import Enum


class ActivityType(str, Enum):
    SEND_TO_FRIENDS     = "Token Transfer"
    PHAROS_IDENTITY     = "Pharos Domain"
    ZENITH_SWAP         = "Zenith Swaps"
    ZENITH_LIQUIDITY    = "Zenith LPs"
    FAROSWAP_SWAP       = "Faroswap Swaps"
    FAROSWAP_LIQUIDITY  = "Faroswap LPs"
    NFT                 = "NFT Badge"
    PRIMUS              = "Primuslabs Send"
    FIAMMA              = "Fiamma Bridge"
    AUTO_STAKING        = "Auto Staking"
    BROKEX              = "Brokex"
    AQUAFLUX            = "Aquaflux"
    OPENFI              = "OpenFi"
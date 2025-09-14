from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from pydantic import (
    BaseModel,
    Field,
    HttpUrl,
    SecretStr,
    field_validator,
)


class WalletSeed(BaseModel):
    private_key: SecretStr = Field(..., description="HEX приватного ключа")
    twitter: str = Field(..., description="Twitter(X) account @username")
    discord: str = Field(..., description="Discord account @username")
    proxy: Optional[str] = Field(
        default=None, description="Прокси http(s)://user:pass@host:port"
    )
    user_agent: Optional[str] = Field(
        default=None, description="UA, которым мы притворяемся"
    )


class Credentials(BaseModel):
    private_key: SecretStr
    jwt_token: SecretStr


class NetworkProfile(BaseModel):
    user_agent: str
    proxy: Optional[str] = None


class Social(BaseModel):
    twitter: str
    discord: str


class Wallet(BaseModel):
    id: Optional[int] = None
    address: str
    credentials: Credentials
    social: Social
    network: NetworkProfile = Field(default_factory=NetworkProfile)
    last_checked: Optional[datetime] = None

    @field_validator("address")
    @classmethod
    def _check_address(cls, v):
        if not (v.startswith("0x") and len(v) == 42):
            raise ValueError("Некорректный адрес")
        return v

    @property
    def can_be_checked(self) -> bool:
        if self.last_checked is None:
            return True
        return self.last_checked + timedelta(hours=3) < datetime.now()

    def __str__(self) -> str:
        short_address = self.address[:4] + "..." + self.address[-4:]
        if self.id:
            return "Wallet {} ({})".format(self.id, short_address)
        return "Wallet ({})".format(short_address)

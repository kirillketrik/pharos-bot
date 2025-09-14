from typing import Optional

from pydantic import BaseModel


class LiquidityConfig(BaseModel):
    token0_address: str
    token0: Optional[str] = None
    token1_address: str
    token1: Optional[str] = None

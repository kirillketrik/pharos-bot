from typing import Optional

from pydantic import BaseModel


class SwapConfig(BaseModel):
    from_token_address: str
    from_token: Optional[str] = None
    to_token_address: str
    to_token: Optional[str] = None
    amount: Optional[float] = None

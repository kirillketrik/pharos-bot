from pydantic import BaseModel


class Balance(BaseModel):
    amount: int
    decimals: int

    @property
    def balance(self) -> float:
        return self.amount / (10 ** self.decimals)

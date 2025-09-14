class ProviderError(Exception):
    pass


class LoginError(ProviderError):
    pass


class ContractNotFoundError(ProviderError):
    pass


class ActivityError(Exception):
    pass


class UnsufficientBalanceError(ActivityError):
    def __init__(self, ticker: str, amount: float, required: float = None):
        self.ticker = ticker
        self.amount = amount
        self.required = required
        msg = (
                f"Unsufficient balance of {ticker}: {amount:.6f}"
                + (f", but required  {required:.6f}" if required is not None else "")
        )
        super().__init__(msg)


class UnapprovedExpensesError(ActivityError):
    pass


class AlreadySignedInTodayError(ActivityError):
    pass


class FaucetAlreadyClaimedError(ActivityError):
    pass

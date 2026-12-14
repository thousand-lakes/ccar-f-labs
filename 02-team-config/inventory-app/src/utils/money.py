"""Money as integer cents. The replacement for legacy_money."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


@dataclass(frozen=True)
class Money:
    cents: int

    @classmethod
    def from_amount(cls, amount) -> "Money":
        d = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return cls(int(d * 100))

    def __add__(self, other: "Money") -> "Money":
        return Money(self.cents + other.cents)

    def to_dollars(self) -> float:
        """Only for the API boundary: everything inside stays in cents."""
        return self.cents / 100

    def __str__(self) -> str:
        return f"${self.cents / 100:,.2f}"

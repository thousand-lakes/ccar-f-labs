"""Customer orders."""
from dataclasses import dataclass, field
from datetime import date
from ..utils.money import Money


@dataclass
class OrderLine:
    sku: str
    quantity: int
    unit_price: float


@dataclass
class Order:
    order_id: str
    placed_on: date
    lines: list = field(default_factory=list)

    def total_cents(self) -> int:
        return sum(Money.from_amount(l.unit_price).cents * l.quantity for l in self.lines)

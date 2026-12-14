"""Customer orders."""
from dataclasses import dataclass, field
from datetime import date
from ..utils.legacy_money import to_cents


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
        return sum(to_cents(l.unit_price) * l.quantity for l in self.lines)

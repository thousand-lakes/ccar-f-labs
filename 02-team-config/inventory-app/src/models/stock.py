"""Stock items."""
from dataclasses import dataclass
from ..utils.money import Money


@dataclass
class StockItem:
    sku: str
    name: str
    quantity: int
    unit_price: float
    reorder_level: int = 5
    warehouse: str = ""

    def value_cents(self) -> int:
        return Money.from_amount(self.unit_price).cents * self.quantity

    def needs_reorder(self) -> bool:
        return self.quantity <= self.reorder_level

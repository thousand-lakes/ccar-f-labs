"""Stock items."""
from dataclasses import dataclass
from ..utils import to_cents


@dataclass
class StockItem:
    sku: str
    name: str
    quantity: int
    unit_price: float
    reorder_level: int = 5

    def value_cents(self) -> int:
        return to_cents(self.unit_price) * self.quantity

    def needs_reorder(self) -> bool:
        return self.quantity <= self.reorder_level

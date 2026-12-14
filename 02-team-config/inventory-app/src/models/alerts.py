"""Low-stock alerts, independent of how they are delivered.

Ops hasn't chosen email, a webhook or a message queue yet. Each of those becomes
one Notifier adapter; the monitor logic doesn't change. Alerts carry cents;
an adapter that sends outside the app converts to dollars at that boundary.
"""
from dataclasses import dataclass
from typing import Optional, Protocol

from .stock import StockItem


@dataclass(frozen=True)
class LowStockAlert:
    sku: str
    name: str
    quantity: int
    reorder_level: int
    warehouse: str
    value_cents: int


class Notifier(Protocol):
    def send(self, alert: LowStockAlert) -> None: ...


class InMemoryNotifier:
    """Default until Ops picks a channel; also used by tests."""

    def __init__(self):
        self.sent: list = []

    def send(self, alert: LowStockAlert) -> None:
        self.sent.append(alert)


class LowStockMonitor:
    """Alerts once per dip: re-arms only after the item is restocked above its reorder level."""

    def __init__(self, notifier: Notifier):
        self.notifier = notifier
        self._alerted: set = set()

    def check(self, item: StockItem) -> Optional[LowStockAlert]:
        if not item.needs_reorder():
            self._alerted.discard(item.sku)
            return None
        if item.sku in self._alerted:
            return None
        alert = LowStockAlert(item.sku, item.name, item.quantity, item.reorder_level,
                              item.warehouse, item.value_cents())
        self.notifier.send(alert)
        self._alerted.add(item.sku)
        return alert

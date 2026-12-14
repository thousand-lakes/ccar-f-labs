"""Handlers for stock levels."""
from ..models.stock import StockItem
from .. import utils
from ..models.alerts import LowStockMonitor


def stock_report(items: list) -> list:
    return [{"sku": i.sku, "value": utils.Money(i.value_cents()).to_dollars(),
             "reorder": i.needs_reorder()} for i in items]


def update_stock(item: StockItem, monitor: LowStockMonitor, payload: dict) -> dict:
    """Stock-change entry point: set the new quantity, then check for a low-stock alert."""
    item.quantity = payload["quantity"]
    alert = monitor.check(item)
    alert_out = None
    if alert:
        alert_out = {"sku": alert.sku, "name": alert.name, "quantity": alert.quantity,
                     "reorder_level": alert.reorder_level, "warehouse": alert.warehouse,
                     "value": utils.Money(alert.value_cents).to_dollars()}
    return {"sku": item.sku, "quantity": item.quantity,
            "reorder": item.needs_reorder(), "alert": alert_out}

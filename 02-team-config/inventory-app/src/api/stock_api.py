"""Handlers for stock levels."""
from ..models.stock import StockItem
from .. import utils


def stock_report(items: list) -> list:
    return [{"sku": i.sku, "value": utils.Money(i.value_cents()).to_dollars(),
             "reorder": i.needs_reorder()} for i in items]

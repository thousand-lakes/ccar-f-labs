"""Daily stock report."""
from datetime import date
from ..utils.dates import fmt_date
from ..utils.money import Money


def daily_header(today: date) -> str:
    return f"Stock report for {fmt_date(today)}"


def total_value(items) -> float:
    return Money(sum(Money.from_amount(i.unit_price).cents * i.quantity for i in items)).to_dollars()

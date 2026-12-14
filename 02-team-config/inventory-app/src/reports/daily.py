"""Daily stock report."""
from datetime import date
from ..utils.dates import fmt_date
from ..utils import to_cents, from_cents


def daily_header(today: date) -> str:
    return f"Stock report for {fmt_date(today)}"


def total_value(items) -> float:
    return from_cents(sum(to_cents(i.unit_price) * i.quantity for i in items))

"""Date helpers."""
from datetime import date, datetime


def fmt_date(d: date) -> str:
    """Format a date as DD/MM/YYYY for reports."""
    return d.strftime("%d/%m/%Y")


def parse_iso(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()

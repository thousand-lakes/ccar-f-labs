"""DEPRECATED: float-based money helpers. Being replaced by utils.money.Money.

Floats lose cents (0.1 + 0.2 != 0.3). New code must use Money.
"""


def to_cents(amount: float) -> int:
    return int(amount * 100)          # bug-prone: truncates instead of rounding


def from_cents(cents: int) -> float:
    return cents / 100

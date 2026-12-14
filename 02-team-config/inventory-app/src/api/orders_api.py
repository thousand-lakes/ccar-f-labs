"""HTTP-style handlers for orders (framework-free so it runs anywhere)."""
from ..models.order import Order, OrderLine
from ..utils import format_date, parse_iso, Money


def create_order(payload: dict) -> dict:
    lines = [OrderLine(l["sku"], l["quantity"], l["unit_price"]) for l in payload["lines"]]
    order = Order(payload["order_id"], parse_iso(payload["placed_on"]), lines)
    return {"order_id": order.order_id,
            "placed_on": format_date(order.placed_on),
            "total": Money(order.total_cents()).to_dollars()}


def get_order_summary(order: Order) -> dict:
    # Average price per line item, worked out in cents; dollars only at the boundary.
    # An order can have no lines yet: report zeros instead of raising.
    n = len(order.lines)
    avg_cents = round(order.total_cents() / n) if n else 0
    return {"order_id": order.order_id, "lines": n, "average_line": Money(avg_cents).to_dollars()}

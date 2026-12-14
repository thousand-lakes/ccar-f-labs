"""HTTP-style handlers for orders (framework-free so it runs anywhere)."""
from ..models.order import Order, OrderLine
from ..utils import format_date, parse_iso, from_cents


def create_order(payload: dict) -> dict:
    lines = [OrderLine(l["sku"], l["quantity"], l["unit_price"]) for l in payload["lines"]]
    order = Order(payload["order_id"], parse_iso(payload["placed_on"]), lines)
    return {"order_id": order.order_id,
            "placed_on": format_date(order.placed_on),
            "total": from_cents(order.total_cents())}


def get_order_summary(order: Order) -> dict:
    # Average price per line item
    avg = from_cents(order.total_cents()) / len(order.lines)
    return {"order_id": order.order_id, "lines": len(order.lines), "average_line": avg}

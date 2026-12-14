"""Mock backend for Exercise 1: plain Python functions, no network, no API key.

Your agent's tools call these functions. Each one returns a dict:

  success:  {"isError": False, ...data...}
  failure:  {"isError": True, "errorCategory": ..., "isRetryable": ..., "message": ...}

Error categories follow the guide (TS 2.2 K2, S1, S2):
  transient  - timeouts / service unavailable  (isRetryable: True)
  validation - malformed input                 (isRetryable: False)
  permission - not allowed to touch this data  (isRetryable: False)
  business   - policy says no                  (isRetryable: False, plus customer_message)

Deliberate traps built into the data (find them while testing):
  * Two customers are both called "Daniel Cohen"            -> TS 5.2 K4, S5
  * Noa Friedman has no orders (empty result, not an error)  -> TS 2.2 S4
  * O-5099 times out the first time it's looked up           -> transient error
  * O-5004 was delivered 57 days ago                         -> business error
  * O-5002 costs $650 (over the $500 human-approval limit)   -> your hook's job, not the backend's
  * O-5099's note is about a competitor's price              -> the policy is silent here
  * Orders carry far more fields than a refund needs         -> TS 5.1 S3

Run `python3 backend.py` to see every function in action.
"""
import json
import re
from pathlib import Path

DATA = Path(__file__).parent / "data"
_customers = json.loads((DATA / "customers.json").read_text())
_orders = json.loads((DATA / "orders.json").read_text())
_refunds = []      # refunds processed in this run
_handoffs = []     # escalations created in this run
_timeouts = {"O-5099": 1}   # remaining simulated timeouts per order

ORDER_ID = re.compile(r"^O-\d{4}$")
CUSTOMER_ID = re.compile(r"^C-\d{4}$")


def _error(category, message, customer_message=None):
    err = {"isError": True, "errorCategory": category,
           "isRetryable": category == "transient", "message": message}
    if customer_message:
        err["customer_message"] = customer_message
    return err


def get_customer(email=None, name=None, customer_id=None):
    """Find customers by exactly one of: email, name, customer_id."""
    given = [k for k, v in {"email": email, "name": name, "customer_id": customer_id}.items() if v]
    if len(given) != 1:
        return _error("validation", "Provide exactly one of email, name or customer_id.")
    if customer_id and not CUSTOMER_ID.match(customer_id):
        return _error("validation", f"'{customer_id}' is not a customer ID (expected C-1234).")
    key, value = given[0], (email or name or customer_id)
    matches = [c for c in _customers if str(c[key]).lower() == value.lower()]
    return {"isError": False, "matches": matches, "match_count": len(matches)}


def lookup_order(order_id, customer_id):
    """Full details of ONE order, by order ID. Requires the verified customer ID."""
    if not ORDER_ID.match(order_id or ""):
        return _error("validation", f"'{order_id}' is not an order ID (expected O-1234).")
    if _timeouts.get(order_id, 0) > 0:
        _timeouts[order_id] -= 1
        return _error("transient", "Order service timed out after 10s. Safe to retry.")
    order = next((o for o in _orders if o["order_id"] == order_id), None)
    if order is None:
        return {"isError": False, "order": None, "note": "No order with this ID."}
    if order["customer_id"] != customer_id:
        return _error("permission", "This order belongs to a different customer.")
    return {"isError": False, "order": order}


def search_orders(customer_id, status=None):
    """List a customer's orders (summary only), optionally filtered by status."""
    if not CUSTOMER_ID.match(customer_id or ""):
        return _error("validation", f"'{customer_id}' is not a customer ID (expected C-1234).")
    found = [o for o in _orders if o["customer_id"] == customer_id
             and (status is None or o["status"] == status)]
    summary = [{k: o[k] for k in ("order_id", "item", "total", "status")} for o in found]
    return {"isError": False, "orders": summary, "count": len(summary)}


def process_refund(order_id, customer_id, amount, reason):
    """Refund an order. The backend enforces the 30-day rule, NOT the $500 rule."""
    order = next((o for o in _orders if o["order_id"] == order_id), None)
    if order is None:
        return _error("validation", f"No order {order_id}.")
    if order["customer_id"] != customer_id:
        return _error("permission", "This order belongs to a different customer.")
    if order["status"] != "delivered":
        return _error("business", "Order not delivered yet.",
                      "This order hasn't been delivered yet, so it can't be refunded. "
                      "I can share the tracking details instead.")
    if order["days_since_delivery"] > 30:
        return _error("business", "Outside the 30-day refund window.",
                      "This order was delivered more than 30 days ago, which is outside "
                      "our 30-day refund window.")
    if amount <= 0 or amount > order["total"]:
        return _error("validation", f"Amount must be between 0 and {order['total']}.")
    _refunds.append({"order_id": order_id, "amount": amount, "reason": reason})
    return {"isError": False, "refund_id": f"R-{len(_refunds):04d}", "amount": amount}


def escalate_to_human(customer_id, root_cause, recommended_action, refund_amount=None, summary=""):
    """Hand the case to a human, who will NOT see the conversation (TS 1.4 S3)."""
    if not root_cause or not recommended_action:
        return _error("validation", "A handoff needs at least root_cause and recommended_action.")
    _handoffs.append(dict(customer_id=customer_id, root_cause=root_cause,
                          refund_amount=refund_amount,
                          recommended_action=recommended_action, summary=summary))
    return {"isError": False, "ticket_id": f"H-{len(_handoffs):04d}",
            "message": "A human agent will contact the customer within 24 hours."}


if __name__ == "__main__":
    demo = [
        ("get_customer by name (two matches)", lambda: get_customer(name="Daniel Cohen")),
        ("search_orders for a customer with none", lambda: search_orders("C-1004")),
        ("lookup_order O-5099 (1st try: timeout)", lambda: lookup_order("O-5099", "C-1003")),
        ("lookup_order O-5099 (2nd try: works)", lambda: lookup_order("O-5099", "C-1003")),
        ("lookup_order wrong customer", lambda: lookup_order("O-5001", "C-1002")),
        ("lookup_order bad ID", lambda: lookup_order("5001", "C-1001")),
        ("refund outside 30 days", lambda: process_refund("O-5004", "C-1002", 45.0, "bulb broke")),
        ("refund $650 (backend allows it!)", lambda: process_refund("O-5002", "C-1001", 650.0, "defective")),
    ]
    for label, fn in demo:
        print(f"--- {label}\n{json.dumps(fn(), indent=2)}\n")

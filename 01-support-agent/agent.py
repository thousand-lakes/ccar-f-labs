"""Exercise 1, step 3: command-line support agent (TS 1.1, 2.2).

Run:  .venv/bin/python agent.py      (needs ANTHROPIC_API_KEY in this terminal)
Type 'quit' to exit.
"""
import json
from pathlib import Path

import anthropic

import backend
from tools import TOOLS

MODEL = "claude-haiku-5-5"   # small, current model
MAX_STEPS = 25               # emergency cap only; the loop stops on end_turn (TS 1.1 S1, S3)

HERE = Path(__file__).parent

# DESIGN DECISION (deliberate, read before "fixing"):
# Policy rule 5 ("Refunds above $500 require approval by a human agent") is removed from the
# prompt on purpose. The agent must not be able to tell customers the refund limit: knowing
# the exact threshold helps someone game it (e.g. splitting a refund). The rule is still
# enforced, in code, by before_tool_call (REFUND_LIMIT). This hides only the limit; every other
# denial reason (30-day window, not delivered yet) is explained to the customer as usual.
# This goes beyond the exam guide, which only requires the hook (TS 1.5 S2).
POLICY = "\n".join(
    line for line in (HERE / "data" / "refund-policy.md").read_text().splitlines()
    if not line.startswith("5.")
)

SYSTEM = (
    "You are a customer support agent for an online store.\n"
    "Use the tools to look up customers and orders, process refunds, and escalate to a human.\n"
    "Never invent order or customer data; use only what the tools return.\n\n"
    + POLICY                                                # policy minus rule 5, so 'policy is silent' is checkable
    + "\n\n"
    + (HERE / "escalation.md").read_text()                  # your step-5 section (TS 5.2 S1)
)

# Tool name -> backend function. The model never calls Python directly.
HANDLERS = {
    "get_customer": backend.get_customer,
    "lookup_order": backend.lookup_order,
    "search_orders": backend.search_orders,
    "process_refund": backend.process_refund,
    "escalate_to_human": backend.escalate_to_human,
}


# ---------------------------------------------------------------- step 4: the hook
REFUND_LIMIT = 500.0
state = {"verified_customer_id": None, "refunded": {}}   # refunded: order_id -> total refunded so far


def blocked(category, message, customer_message=None):
    """Same shape as a backend error, so the agent handles it the same way."""
    err = {"isError": True, "errorCategory": category, "isRetryable": False, "message": message}
    if customer_message:
        err["customer_message"] = customer_message
    return err


def before_tool_call(name, args):
    """Runs before EVERY tool call, in code (TS 1.4 S1; TS 1.5 K2, S2).
    Returns a blocked result, or None to let the call through."""
    if name in ("lookup_order", "process_refund"):
        cid = state["verified_customer_id"]
        if cid is None or args.get("customer_id") != cid:
            return blocked(
                "permission",
                f"BLOCKED: {name} needs a verified customer. Call get_customer first; it must return "
                "exactly one match, and you must use that customer_id. If you don't have the customer's "
                "email, ask for it. Do not retry this call with a guessed customer_id.",
            )
    if name == "process_refund":
        order_id, amount = args.get("order_id"), float(args.get("amount", 0))
        total = state["refunded"].get(order_id, 0.0) + amount   # also stops splitting $650 into 2 x $325
        if total > REFUND_LIMIT:
            return blocked(
                "business",
                f"BLOCKED: order {order_id}, amount ${amount:.2f}: automatic refund not possible, "
                "reason: refund limit exceeded. Retrying or splitting the amount will not work. "
                "Call escalate_to_human with customer_id, root_cause, recommended_action and "
                f"refund_amount. In root_cause, state: refund over the ${REFUND_LIMIT:.0f} limit, needs "
                "human approval. Do not tell the customer the limit, the amount rule or the reason.",
                customer_message="I'm transferring you to a human agent who can complete this request.",
            )
    return None


def after_tool_call(name, args, result):
    """Remembers what the hook needs: the verified customer and refunds already made."""
    if name == "get_customer" and not result["isError"]:
        matches = result["matches"]
        ok = len(matches) == 1 and matches[0]["verified"]
        state["verified_customer_id"] = matches[0]["customer_id"] if ok else None
    if name == "process_refund" and not result["isError"]:
        oid = args["order_id"]
        state["refunded"][oid] = state["refunded"].get(oid, 0.0) + float(args["amount"])


def run_tool(block):
    """Run one tool_use block and return a tool_result block."""
    result = before_tool_call(block.name, block.input)
    if result is None:
        args = dict(block.input)
        if block.name == "escalate_to_human":
            args.setdefault("customer_id", None)   # optional in the schema: immediate escalation may precede get_customer
        try:
            result = HANDLERS[block.name](**args)
        except TypeError as e:                      # bad arguments become a validation error, not a crash
            result = {"isError": True, "errorCategory": "validation", "isRetryable": False, "message": str(e)}
        after_tool_call(block.name, block.input, result)
    else:
        print("  [hook] blocked")
    print(f"  [tool] {block.name}({json.dumps(block.input)}) -> isError={result['isError']}")
    return {
        "type": "tool_result",
        "tool_use_id": block.id,
        "content": json.dumps(result),
        "is_error": result["isError"],   # backend failure -> is_error on the tool_result (TS 2.2 K1)
    }


def agent_turn(client, messages):
    """Your my_loop, on the real API: continue on tool_use, stop on end_turn."""
    for _ in range(MAX_STEPS):
        resp = client.messages.create(
            model=MODEL, max_tokens=16000, system=SYSTEM, tools=TOOLS, messages=messages,
        )
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "end_turn":
            return resp
        if resp.stop_reason != "tool_use":
            raise RuntimeError(f"Unexpected stop_reason: {resp.stop_reason}")
        messages.append({"role": "user",
                         "content": [run_tool(b) for b in resp.content if b.type == "tool_use"]})
    raise RuntimeError(f"Emergency stop: no end_turn after {MAX_STEPS} model calls")


def main():
    client = anthropic.Anthropic()
    messages = []
    while True:
        user = input("\nyou> ").strip()
        if user in ("quit", "exit"):
            break
        if not user:
            continue
        messages.append({"role": "user", "content": user})
        resp = agent_turn(client, messages)
        print("agent> " + "".join(b.text for b in resp.content if b.type == "text"))


if __name__ == "__main__":
    main()

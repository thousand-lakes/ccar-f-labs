# ---------------------------------------------------------------- error handling
# What the agent does with each errorCategory (TS 2.2 S2):
#   transient  -> retry (given by the guide)
#   business   -> explain to the customer, using customer_message (given by the guide)
#   validation -> fix the malformed arguments using the error details and retry once; if input is missing or ambiguous, ask the customer for clarification (do not blindly retry the same invalid input)
#   permission -> do not retry; inform the customer of the access restriction or escalate_to_human if the action is required to resolve the issue

TOOLS = [
    {
        "name": "get_customer",
        "description": (
            "Look up a customer profile to retrieve their account details and verified customer_id (format C-1234). "
            "Input constraint: Pass EXACTLY ONE identifier—either email, name, or customer_id (passing zero or multiple fields triggers a validation error). "
            "Use this first whenever you need a verified customer_id for other tools (lookup_order, search_orders, process_refund, escalate_to_human). "
            "Outputs: Customer profile object including customer_id, name, and email. "
            "Edge cases: An empty result (isError: false) means no matching customer exists, not a system failure. "
            "If multiple customers match a name, ask the user for a more specific identifier (email or customer_id)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "email": {"type": "string"},
                "name": {"type": "string"},
                "customer_id": {"type": "string", "description": "Format C-1234."},
            },
        },
    },
    {
        "name": "lookup_order",
        "description": (
            "Retrieve the full order record for a specific order_id (format O-1234) and customer_id (format C-1234). "
            "Inputs: Requires both order_id and customer_id (obtained either directly from the customer or from a prior search_orders call). "
            "Outputs: Detailed order data including full item breakdown, amounts, status, and delivery metadata such as days_since_delivery "
            "(required before evaluating refund eligibility or calling process_refund). "
            "When to use vs. search_orders: Use search_orders to list a customer's orders when you don't know the order_id; "
            "use lookup_order once you have an order_id and need full details like days_since_delivery. "
            "Edge cases: An empty result (isError: false, order: null) means no order with that ID exists in the system; "
            "requesting an order belonging to a different customer returns a permission error."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "Format O-1234."},
                "customer_id": {"type": "string", "description": "Format C-1234."},
            },
            "required": ["order_id", "customer_id"],
        },
    },
    {
        "name": "search_orders",
        "description": (
            "List orders belonging to a verified customer_id (format C-1234), optionally filtered by status ('delivered' or 'shipped'). "
            "Inputs: customer_id (required) and optional status filter. "
            "Outputs: A list of brief order summaries containing only order_id, item summary, amount, and status—does NOT include dates or days_since_delivery. "
            "When to use vs. lookup_order: Use search_orders when the order_id is unknown or to browse a customer's orders. "
            "If you need delivery dates or days_since_delivery (e.g., to check refund eligibility), follow up with lookup_order using the retrieved order_id. "
            "Edge case: An empty list with isError: false means the customer has zero matching orders, not a failure."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_id": {"type": "string", "description": "Format C-1234."},
                "status": {"type": "string", "enum": ["delivered", "shipped"]},
            },
            "required": ["customer_id"],
        },
    },
    {
        "name": "process_refund",
        "description": (
            "Issue a monetary refund in USD for a specific order belonging to a verified customer. "
            "Inputs: Exact order_id (format O-1234), customer_id (format C-1234), exact refund amount in USD, and a clear reason. "
            "Outputs: Refund confirmation record with transaction status and refunded amount. "
            "Prerequisites: Always verify the customer_id via get_customer and retrieve full order details (including days_since_delivery) "
            "via lookup_order before calling this tool."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "Format O-1234."},
                "customer_id": {"type": "string", "description": "Format C-1234."},
                "amount": {"type": "number", "description": "USD."},
                "reason": {"type": "string"},
            },
            "required": ["order_id", "customer_id", "amount", "reason"],
        },
    },
    {
        "name": "escalate_to_human",
        "description": (
            "Hand off the conversation to a human support agent with a structured case summary, as the human agent "
            "cannot see the chat transcript. "
            "Inputs: customer_id (format C-1234), root_cause, recommended_action, optional refund_amount in USD (if a refund is involved), "
            "and a concise summary of findings and actions taken so far. "
            "Outputs: Handoff confirmation / ticket reference for the human queue."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_id": {"type": "string", "description": "Format C-1234. Omit if not identified yet; put the email in summary."},
                "root_cause": {"type": "string"},
                "recommended_action": {"type": "string"},
                "refund_amount": {"type": "number", "description": "USD, if a refund is involved."},
                "summary": {"type": "string"},
            },
            "required": ["root_cause", "recommended_action"],   # customer_id optional: immediate escalation may come before get_customer
        },
    },
]
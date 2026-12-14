"""Team MCP server: the warehouse stock system (Exercise 2).

Needs INVENTORY_API_TOKEN in its environment. .mcp.json passes it in with
${INVENTORY_API_TOKEN} expansion, so the token never gets committed (TS 2.4 K2).
"""
import os
from mini_mcp import MiniMCP

STOCK = {
    "MUG-01": {"name": "Ceramic mug", "quantity": 3, "reorder_level": 5, "warehouse": "TLV-2"},
    "PLT-02": {"name": "Dinner plate", "quantity": 40, "reorder_level": 10, "warehouse": "TLV-2"},
    "LMP-07": {"name": "Desk lamp", "quantity": 0, "reorder_level": 4, "warehouse": "HFA-1"},
}
mcp = MiniMCP("warehouse-stock")


def _auth():
    if not os.environ.get("INVENTORY_API_TOKEN"):
        return {"isError": True, "errorCategory": "permission", "isRetryable": False,
                "message": "INVENTORY_API_TOKEN is not set for this server."}
    return None


@mcp.tool("get_stock_level",
          "Live warehouse quantity for ONE product, by SKU (format AAA-00, e.g. MUG-01). "
          "Use this instead of searching the codebase: stock levels are not stored in code. "
          "Returns quantity, reorder level and warehouse. Unknown SKU -> empty result, not an error.",
          {"sku": {"type": "string", "description": "Product SKU, e.g. MUG-01"}}, required=["sku"])
def get_stock_level(sku):
    return _auth() or {"isError": False, "sku": sku, "item": STOCK.get(sku)}


@mcp.tool("list_low_stock",
          "All products at or below their reorder level, across every warehouse. "
          "Use for 'what needs reordering' questions; use get_stock_level for one known SKU.",
          {})
def list_low_stock():
    return _auth() or {"isError": False, "items": [
        {"sku": k, **v} for k, v in STOCK.items() if v["quantity"] <= v["reorder_level"]]}


@mcp.resource("warehouse://catalog", "Product catalog",
              "Every SKU with its product name: browse this before calling tools (TS 2.4 K4).")
def catalog():
    return [{"sku": k, "name": v["name"]} for k, v in STOCK.items()]


if __name__ == "__main__":
    mcp.run()

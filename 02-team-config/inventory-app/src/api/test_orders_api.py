import unittest
from datetime import date
from src.api.orders_api import create_order, get_order_summary
from src.models.order import Order


class TestOrdersApi(unittest.TestCase):
    def test_create_order_total(self):
        out = create_order({"order_id": "A1", "placed_on": "2026-11-16",
                            "lines": [{"sku": "S1", "quantity": 2, "unit_price": 10.0}]})
        self.assertEqual(out["total"], 20.0)
        self.assertEqual(out["placed_on"], "16/11/2026")

    def test_summary_of_empty_order(self):
        # Orders can be created before any lines are added.
        out = get_order_summary(Order("A2", date(2026, 11, 16), []))
        self.assertEqual(out["lines"], 0)


if __name__ == "__main__":
    unittest.main()

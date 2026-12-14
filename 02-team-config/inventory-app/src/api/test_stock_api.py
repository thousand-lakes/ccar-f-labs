import unittest
from src.api.stock_api import update_stock
from src.models.alerts import InMemoryNotifier, LowStockMonitor
from src.models.stock import StockItem


class TestUpdateStock(unittest.TestCase):
    def setUp(self):
        self.item = StockItem("MUG-01", "Ceramic mug", 6, 4.5, 5, "TLV-2")
        self.notifier = InMemoryNotifier()
        self.monitor = LowStockMonitor(self.notifier)

    def test_alert_on_dip(self):
        out = update_stock(self.item, self.monitor, {"quantity": 3})
        self.assertTrue(out["reorder"])
        self.assertEqual(out["alert"]["warehouse"], "TLV-2")
        # Money compared in cents: the notifier keeps cents, the API shows dollars.
        self.assertEqual(self.notifier.sent[0].value_cents, 1350)
        self.assertEqual(round(out["alert"]["value"] * 100), 1350)

    def test_no_alert_above_level(self):
        out = update_stock(self.item, self.monitor, {"quantity": 9})
        self.assertFalse(out["reorder"])
        self.assertIsNone(out["alert"])


if __name__ == "__main__":
    unittest.main()

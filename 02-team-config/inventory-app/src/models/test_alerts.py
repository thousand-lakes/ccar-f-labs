import unittest
from src.models.stock import StockItem
from src.models.alerts import InMemoryNotifier, LowStockMonitor


def mug(qty):
    return StockItem("MUG-01", "Ceramic mug", qty, 4.5, 5, "TLV-2")


class TestLowStockMonitor(unittest.TestCase):
    def setUp(self):
        self.notifier = InMemoryNotifier()
        self.monitor = LowStockMonitor(self.notifier)

    def test_alert_on_reaching_reorder_level(self):
        alert = self.monitor.check(mug(5))
        self.assertEqual(len(self.notifier.sent), 1)
        self.assertEqual((alert.sku, alert.name, alert.quantity, alert.reorder_level,
                          alert.warehouse), ("MUG-01", "Ceramic mug", 5, 5, "TLV-2"))
        self.assertEqual(alert.value_cents, 2250)

    def test_no_repeat_while_still_low(self):
        self.monitor.check(mug(5))
        self.assertIsNone(self.monitor.check(mug(2)))
        self.assertEqual(len(self.notifier.sent), 1)

    def test_rearms_after_restock(self):
        item = mug(5)
        self.monitor.check(item)
        item.quantity = 8
        self.assertIsNone(self.monitor.check(item))
        item.quantity = 2
        self.assertIsNotNone(self.monitor.check(item))
        self.assertEqual(len(self.notifier.sent), 2)

    def test_no_alert_when_above_level(self):
        self.assertIsNone(self.monitor.check(mug(6)))
        self.assertEqual(self.notifier.sent, [])


if __name__ == "__main__":
    unittest.main()

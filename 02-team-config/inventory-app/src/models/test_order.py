import unittest
from datetime import date
from src.models.order import Order, OrderLine


class TestOrder(unittest.TestCase):
    def test_total_cents_rounds_not_truncates(self):
        # 0.29 * 100 is 28.999... in floats; truncating gave 84 instead of 87.
        order = Order("A3", date(2026, 12, 15), [OrderLine("S2", 3, 0.29)])
        self.assertEqual(order.total_cents(), 87)


if __name__ == "__main__":
    unittest.main()

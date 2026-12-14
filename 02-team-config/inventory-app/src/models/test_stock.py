import unittest
from src.models.stock import StockItem


class TestStock(unittest.TestCase):
    def test_reorder(self):
        self.assertTrue(StockItem("S1", "Mug", 3, 4.5).needs_reorder())

    def test_value(self):
        self.assertEqual(StockItem("S2", "Plate", 3, 0.29).value_cents(), 87)


if __name__ == "__main__":
    unittest.main()

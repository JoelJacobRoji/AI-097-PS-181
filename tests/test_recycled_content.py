import unittest
from decimal import Decimal

from src.compliance.recycled_content import calculate_recycled_content_obligation


class RecycledContentTests(unittest.TestCase):
    def test_calculates_30_percent_of_current_year_quantity(self):
        self.assertEqual(calculate_recycled_content_obligation("200"), Decimal("60.000"))

    def test_zero_is_a_valid_quantity(self):
        self.assertEqual(calculate_recycled_content_obligation("0"), Decimal("0.000"))

    def test_accepts_decimal(self):
        self.assertEqual(calculate_recycled_content_obligation(Decimal("12.500")), Decimal("3.750"))

    def test_half_up_rounding_is_provisional(self):
        self.assertEqual(calculate_recycled_content_obligation("0.005"), Decimal("0.002"))

    def test_invalid_quantities_are_rejected(self):
        for quantity in ("-1", "NaN", "Infinity", "abc", None, 0.1):
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                calculate_recycled_content_obligation(quantity)


if __name__ == "__main__":
    unittest.main()

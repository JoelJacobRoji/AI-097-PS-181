import unittest
from decimal import Decimal

from src.compliance.target_base import calculate_target_base


class TargetBaseTests(unittest.TestCase):
    def test_uses_only_latest_two_years(self):
        self.assertEqual(calculate_target_base(["80", "100", "140"]), Decimal("120.000"))

    def test_uses_single_available_year(self):
        self.assertEqual(calculate_target_base(["75"]), Decimal("75.000"))

    def test_zero_is_a_real_quantity(self):
        self.assertEqual(calculate_target_base(["0", "100"]), Decimal("50.000"))

    def test_decimal_inputs(self):
        self.assertEqual(calculate_target_base([Decimal("1.100"), Decimal("2.200")]), Decimal("1.650"))

    def test_half_up_rounding_is_provisional(self):
        self.assertEqual(calculate_target_base(["0.000", "0.001"]), Decimal("0.001"))

    def test_empty_history_is_provisionally_rejected(self):
        with self.assertRaises(ValueError):
            calculate_target_base([])

    def test_invalid_quantities_are_rejected(self):
        for quantity in ("-1", "NaN", "Infinity", "abc", None, 0.1):
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                calculate_target_base([quantity])


if __name__ == "__main__":
    unittest.main()

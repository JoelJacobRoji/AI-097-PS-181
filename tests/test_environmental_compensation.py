import unittest
from decimal import Decimal

from src.compliance.environmental_compensation import calculate_environmental_compensation


class EnvironmentalCompensationTests(unittest.TestCase):
    def test_category_iii_with_previous_shortfall(self):
        self.assertEqual(calculate_environmental_compensation("8", "III", True, False), Decimal("120000"))

    def test_category_ii_with_two_previous_shortfalls(self):
        self.assertEqual(calculate_environmental_compensation("4", "II", True, True), Decimal("60000"))

    def test_all_category_rates_without_previous_shortfall(self):
        for category, expected in (("I", "5000"), ("II", "7500"), ("III", "10000"), ("IV", "5000")):
            with self.subTest(category=category):
                self.assertEqual(calculate_environmental_compensation("1", category, False, False), Decimal(expected))

    def test_shortfall_two_years_ago_alone_has_no_multiplier(self):
        self.assertEqual(calculate_environmental_compensation("1", "I", False, True), Decimal("5000"))

    def test_rounds_half_up_to_rupee(self):
        self.assertEqual(calculate_environmental_compensation("0.001", "II", False, False), Decimal("8"))

    def test_zero_shortfall(self):
        self.assertEqual(calculate_environmental_compensation("0", "III", True, True), Decimal("0"))

    def test_invalid_inputs(self):
        for amount, category, previous, earlier in (("-1", "I", False, False),
                ("NaN", "I", False, False), ("abc", "I", False, False),
                (0.1, "I", False, False), ("1", "V", False, False),
                ("1", "I", 1, False)):
            with self.subTest(amount=amount, category=category, previous=previous):
                with self.assertRaises(ValueError):
                    calculate_environmental_compensation(amount, category, previous, earlier)


if __name__ == "__main__":
    unittest.main()

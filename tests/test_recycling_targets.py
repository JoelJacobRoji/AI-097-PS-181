import unittest
from decimal import Decimal

from src.compliance.recycling_targets import calculate_targets


class RecyclingTargetTests(unittest.TestCase):
    def test_category_ii_fy2(self):
        self.assertEqual(calculate_targets("200", "II", 2)["recycling"], Decimal("80.000"))

    def test_category_i_fy5_capped(self):
        self.assertEqual(calculate_targets("100", "I", 5)["recycling"], Decimal("80.000"))

    def test_starting_rates_and_caps(self):
        for category, initial, cap in (("I", "50.000", "80.000"),
                                       ("II", "30.000", "70.000"),
                                       ("III", "30.000", "60.000")):
            with self.subTest(category=category):
                self.assertEqual(calculate_targets("100", category, 1)["recycling"], Decimal(initial))
                self.assertEqual(calculate_targets("100", category, 10)["recycling"], Decimal(cap))

    def test_category_iv_has_composting_but_no_recycling(self):
        self.assertEqual(calculate_targets("25", "IV", 1),
                         {"recycling": Decimal("0.000"), "composting": Decimal("25.000")})

    def test_fractional_target_rounding_is_provisional(self):
        self.assertEqual(calculate_targets("0.001", "I", 1)["recycling"], Decimal("0.001"))

    def test_invalid_inputs(self):
        for base, category, year in (("-1", "I", 1), ("NaN", "I", 1),
                                     ("abc", "I", 1), (1.5, "I", 1),
                                     ("1", "V", 1), ("1", "I", 0),
                                     ("1", "I", True)):
            with self.subTest(base=base, category=category, year=year):
                with self.assertRaises(ValueError):
                    calculate_targets(base, category, year)


if __name__ == "__main__":
    unittest.main()

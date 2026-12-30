import unittest
from decimal import Decimal

from src.compliance.carry_forward import carry_forward_limit, is_shortfall_within_five_percent


class CarryForwardLimitTests(unittest.TestCase):
    def test_ten_percent_of_next_target(self):
        self.assertEqual(carry_forward_limit("200"), Decimal("20"))

    def test_limit_is_not_rounded_before_comparison(self):
        self.assertEqual(carry_forward_limit("0.001"), Decimal("0.00010"))

    def test_invalid_target(self):
        for value in ("-1", "NaN", "Infinity", "abc", None, 0.1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                carry_forward_limit(value)


class ShortfallThresholdTests(unittest.TestCase):
    def test_six_percent_is_not_within_limit(self):
        self.assertFalse(is_shortfall_within_five_percent("200", "12"))

    def test_exactly_five_percent_is_within_limit(self):
        self.assertTrue(is_shortfall_within_five_percent("200", "10"))

    def test_less_than_five_percent_is_within_limit(self):
        self.assertTrue(is_shortfall_within_five_percent("100", "4"))

    def test_zero_is_not_a_shortfall(self):
        self.assertFalse(is_shortfall_within_five_percent("100", "0"))
        self.assertFalse(is_shortfall_within_five_percent("0", "0"))

    def test_shortfall_and_target_must_be_valid(self):
        for target, shortfall in (("100", "-1"), ("-1", "1"), ("100", "NaN")):
            with self.subTest(target=target, shortfall=shortfall), self.assertRaises(ValueError):
                is_shortfall_within_five_percent(target, shortfall)


if __name__ == "__main__":
    unittest.main()

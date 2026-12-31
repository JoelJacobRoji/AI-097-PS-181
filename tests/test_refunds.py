import unittest
from datetime import date
from decimal import Decimal

from src.compliance.refunds import calculate_full_shortfall_refund


class RefundTests(unittest.TestCase):
    def setUp(self):
        self.fy_end = date(2026, 3, 31)

    def test_less_than_one_year(self):
        self.assertEqual(calculate_full_shortfall_refund("100000", self.fy_end, date(2026, 9, 30)), Decimal("75000"))

    def test_between_one_and_two_years(self):
        self.assertEqual(calculate_full_shortfall_refund("80000", self.fy_end, date(2027, 10, 1)), Decimal("48000"))

    def test_between_two_and_three_years(self):
        self.assertEqual(calculate_full_shortfall_refund("100000", self.fy_end, date(2028, 10, 1)), Decimal("40000"))

    def test_after_three_years(self):
        self.assertEqual(calculate_full_shortfall_refund("100000", self.fy_end, date(2029, 4, 1)), Decimal("0"))

    def test_anniversaries_and_following_days(self):
        cases = ((date(2027, 3, 31), "75"), (date(2027, 4, 1), "60"),
                 (date(2028, 3, 31), "60"), (date(2028, 4, 1), "40"),
                 (date(2029, 3, 31), "40"), (date(2029, 4, 1), "0"))
        for fulfilled_on, expected in cases:
            with self.subTest(fulfilled_on=fulfilled_on):
                self.assertEqual(calculate_full_shortfall_refund("100", self.fy_end, fulfilled_on), Decimal(expected))

    def test_supported_dates_near_maximum_year(self):
        self.assertEqual(calculate_full_shortfall_refund("100", date(9998, 3, 31), date(9999, 12, 31)), Decimal("60"))
        self.assertEqual(calculate_full_shortfall_refund("100", date(9999, 3, 31), date(9999, 12, 31)), Decimal("75"))

    def test_result_is_not_rounded_without_a_policy(self):
        self.assertEqual(calculate_full_shortfall_refund("1", self.fy_end, date(2026, 8, 1)), Decimal("0.75"))

    def test_invalid_inputs(self):
        cases = (("-1", self.fy_end, date(2026, 4, 1)),
                 ("NaN", self.fy_end, date(2026, 4, 1)),
                 (0.1, self.fy_end, date(2026, 4, 1)),
                 ("100", self.fy_end, self.fy_end),
                 ("100", date(2026, 1, 1), date(2026, 4, 1)),
                 ("100", "2026-03-31", date(2026, 4, 1)))
        for amount, end, fulfilled in cases:
            with self.subTest(amount=amount, end=end, fulfilled=fulfilled):
                with self.assertRaises(ValueError):
                    calculate_full_shortfall_refund(amount, end, fulfilled)


if __name__ == "__main__":
    unittest.main()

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

    def test_exact_anniversaries_need_clarification(self):
        for year in (2027, 2028, 2029):
            with self.subTest(year=year), self.assertRaises(ValueError):
                calculate_full_shortfall_refund("100", self.fy_end, date(year, 3, 31))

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

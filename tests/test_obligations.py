import unittest
from decimal import Decimal

from src.compliance.obligations import calculate_category_obligations
from src.compliance.pibo import Pibo


class PiboRecordTests(unittest.TestCase):
    def setUp(self):
        self.pibo = Pibo("P1", "Example PIBO", "Producer")

    def test_record_zero_is_distinct_from_missing(self):
        self.pibo.record_quantity(2025, "I", "0")
        self.assertEqual(self.pibo.get_quantity(2025, "I"), Decimal("0.000"))
        self.assertIsNone(self.pibo.get_quantity(2025, "II"))

    def test_duplicate_does_not_overwrite(self):
        self.pibo.record_quantity(2025, "I", "10")
        with self.assertRaises(ValueError):
            self.pibo.record_quantity(2025, "I", "20")
        self.assertEqual(self.pibo.get_quantity(2025, "I"), Decimal("10.000"))

    def test_rejects_invalid_records(self):
        for year, category, quantity in ((2025, "V", "1"), (True, "I", "1"),
                                          (2025, "I", "-1"), (2025, "I", "NaN"),
                                          (2025, "I", "0.0001"), (2025, "I", 0.1)):
            with self.subTest(year=year, category=category, quantity=quantity):
                with self.assertRaises(ValueError):
                    self.pibo.record_quantity(year, category, quantity)


class ObligationIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.pibo = Pibo("P1", "Example PIBO", "Producer")

    def test_category_i_uses_previous_years_for_recycling_and_current_year_for_rc(self):
        self.pibo.record_quantity(2024, "I", "100")
        self.pibo.record_quantity(2025, "I", "120")
        self.pibo.record_quantity(2026, "I", "200")
        result = calculate_category_obligations(self.pibo, 2026, 2, "I")
        self.assertEqual(result["target_base"], Decimal("110.000"))
        self.assertEqual(result["recycling"], Decimal("66.000"))
        self.assertEqual(result["recycled_content"], Decimal("60.000"))
        self.assertEqual(result["composting"], Decimal("0.000"))

    def test_zero_previous_quantity_is_not_missing(self):
        self.pibo.record_quantity(2024, "II", "0")
        self.pibo.record_quantity(2025, "II", "100")
        result = calculate_category_obligations(self.pibo, 2026, 2, "II")
        self.assertEqual(result["target_base"], Decimal("50.000"))
        self.assertEqual(result["recycling"], Decimal("20.000"))

    def test_single_latest_available_history_is_used_provisionally(self):
        self.pibo.record_quantity(2022, "II", "50")
        self.pibo.record_quantity(2024, "II", "80")
        result = calculate_category_obligations(self.pibo, 2026, 1, "II")
        self.assertEqual(result["target_base"], Decimal("80.000"))

    def test_no_history_is_rejected(self):
        with self.assertRaises(ValueError):
            calculate_category_obligations(self.pibo, 2026, 1, "II")

    def test_missing_current_category_i_is_not_treated_as_zero(self):
        self.pibo.record_quantity(2025, "I", "100")
        with self.assertRaises(ValueError):
            calculate_category_obligations(self.pibo, 2026, 1, "I")

    def test_category_iv_target_is_separate_and_provisional(self):
        self.pibo.record_quantity(2025, "IV", "10")
        result = calculate_category_obligations(self.pibo, 2026, 1, "IV")
        self.assertEqual(result["recycling"], Decimal("0.000"))
        self.assertEqual(result["composting"], Decimal("10.000"))


if __name__ == "__main__":
    unittest.main()

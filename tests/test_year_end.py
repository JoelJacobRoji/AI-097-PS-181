import json
import subprocess
import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.certificates.allocation import allocate_category_ii
from src.compliance.pibo import Pibo
from src.compliance.year_end import RecyclingYearHistory


class RecyclingYearEndTests(unittest.TestCase):
    def setUp(self):
        self.pibo = Pibo("P1", "Example", "Producer")
        for year in (2024, 2025, 2026, 2027, 2028):
            self.pibo.record_quantity(year, "II", "100")
        self.history = RecyclingYearHistory("P1", "II", 2026, False, False, False, False)
        self.states = {}

    def prepare(self, year, fy_number, applied):
        result = allocate_category_ii(self.pibo, {}, year, fy_number, date(year, 5, 1), self.states)
        state = self.states[("P1", year, "II")]
        state["total_applied"] = Decimal(applied)
        if Decimal(applied) > 0:
            state["applications"] = [{"certificate_id": "TEST", "source_category": "II",
                                     "certificate_type": "RECYCLING", "rc_flag": False,
                                     "purpose": "RECYCLING", "tonnes": applied,
                                     "carried_forward": False, "applied_on": date(year, 5, 1).isoformat()}]
        return result

    def close(self, year, request=True):
        return self.history.close_year(self.pibo, year, date(year + 1, 3, 31), request, self.states)

    def test_deferral_then_second_request_calculates_whole_shortfall_ec(self):
        self.prepare(2026, 2, "38.000")
        first = self.close(2026)
        self.assertTrue(first["deferred"])
        self.assertEqual(first["shortfall"], Decimal("2.000"))
        self.assertEqual(first["ec_payable"], Decimal("0"))
        self.prepare(2027, 3, "48.000")
        second = self.close(2027)
        self.assertFalse(second["deferred"])
        self.assertEqual(second["deferral_status"], "ALREADY_USED_IN_WINDOW")
        self.assertEqual(second["ec_payable"], Decimal("22500"))

    def test_over_five_percent_applies_ec_to_entire_shortfall(self):
        self.prepare(2026, 2, "37.000")
        result = self.close(2026)
        self.assertEqual(result["deferral_status"], "OVER_FIVE_PERCENT")
        self.assertEqual(result["ec_payable"], Decimal("22500"))

    def test_deferral_available_again_after_rolling_window(self):
        self.prepare(2026, 2, "38.000")
        self.assertTrue(self.close(2026)["deferred"])
        self.prepare(2027, 3, "48.000")
        self.assertFalse(self.close(2027)["deferred"])
        self.prepare(2028, 4, "58.000")
        self.assertFalse(self.close(2028)["deferred"])
        self.prepare(2029, 5, "68.000")
        self.assertTrue(self.close(2029)["deferred"])

    def test_request_is_optional_and_no_shortfall_does_not_use_deferral(self):
        self.prepare(2026, 2, "40.000")
        first = self.close(2026)
        self.assertEqual(first["deferral_status"], "NO_SHORTFALL")
        self.prepare(2027, 3, "48.000")
        second = self.close(2027, request=False)
        self.assertEqual(second["deferral_status"], "NOT_REQUESTED")
        self.assertEqual(second["ec_payable"], Decimal("15000"))

    def test_prior_history_affects_multiplier_and_deferral(self):
        history = RecyclingYearHistory("P1", "II", 2026, True, True, True, False)
        self.prepare(2026, 2, "38.000")
        record = history.close_year(self.pibo, 2026, date(2027, 3, 31), True, self.states)
        self.assertEqual(record["deferral_status"], "ALREADY_USED_IN_WINDOW")
        self.assertEqual(record["ec_payable"], Decimal("30000"))

    def test_cannot_reopen_or_allocate_after_close(self):
        self.prepare(2026, 2, "38.000")
        self.close(2026)
        with self.assertRaises(ValueError):
            self.close(2026)
        with self.assertRaises(ValueError):
            allocate_category_ii(self.pibo, {}, 2026, 2, date(2027, 3, 31), self.states)

    def test_requires_sequential_years_and_exact_year_end(self):
        self.prepare(2026, 2, "38.000")
        with self.assertRaises(ValueError):
            self.history.close_year(self.pibo, 2026, date(2027, 3, 30), True, self.states)
        self.close(2026)
        self.prepare(2028, 4, "58.000")
        with self.assertRaises(ValueError):
            self.close(2028)

    def test_rejects_invalid_history_and_missing_allocation(self):
        with self.assertRaises(ValueError):
            RecyclingYearHistory("P1", "II", 2026, False, True, False, False)
        with self.assertRaises(ValueError):
            self.close(2026)

    def test_report_is_a_snapshot_and_retrieval_returns_a_copy(self):
        self.prepare(2026, 2, "38.000")
        self.close(2026)
        report = self.history.get_report(2026)
        self.assertEqual(report["applications"][0]["tonnes"], "38.000")
        report["applications"][0]["tonnes"] = "0.000"
        self.states[("P1", 2026, "II")]["applications"][0]["tonnes"] = "1.000"
        self.assertEqual(self.history.get_report(2026)["applications"][0]["tonnes"], "38.000")
        with self.assertRaises(ValueError):
            self.history.get_report(2027)

    def test_close_rejects_application_log_that_does_not_match_total(self):
        self.prepare(2026, 2, "38.000")
        self.states[("P1", 2026, "II")]["applications"] = []
        with self.assertRaises(ValueError):
            self.close(2026)
        self.assertFalse(self.states[("P1", 2026, "II")].get("closed", False))

    def test_example_command_file(self):
        root = Path(__file__).resolve().parent.parent
        completed = subprocess.run([sys.executable, "-m", "src.main", "examples/recycling_year_end.jsonl"],
                                   cwd=root, text=True, capture_output=True, check=True)
        results = [json.loads(line) for line in completed.stdout.splitlines()]
        self.assertTrue(results[10]["deferred"])
        self.assertEqual(results[10]["ec_payable"], "0")
        self.assertEqual(results[-1]["deferral_status"], "ALREADY_USED_IN_WINDOW")
        self.assertEqual(results[-1]["ec_payable"], "22500")
        self.assertEqual(results[-2]["applications"][0]["certificate_id"], "C1")
        self.assertEqual(results[-2]["applications"][0]["tonnes"], "38.000")
        self.assertEqual(results[-1]["applications"][0]["certificate_id"], "C2")
        self.assertEqual(results[-1]["report_status"], "PROVISIONAL")
        self.assertEqual(results[-1]["rule_ids_status"], "NOT_IMPLEMENTED")


if __name__ == "__main__":
    unittest.main()

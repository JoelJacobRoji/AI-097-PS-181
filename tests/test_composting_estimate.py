"""Test caller-asserted Category IV deferral and EC estimates."""

import json
import unittest
from decimal import Decimal
from pathlib import Path

from src.compliance.composting_estimate import estimate_composting_compliance
from src.compliance.pibo import Pibo
from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


class CompostingEstimateTests(unittest.TestCase):
    def setUp(self):
        self.pibo = Pibo("P1", "Example", "Producer")
        self.pibo.record_quantity(2024, "IV", "10")
        self.pibo.record_quantity(2025, "IV", "20")

    def estimate(self, tonnes, request=False, previous=False, previous_deferred=False,
                 earlier=False, earlier_deferred=False):
        return estimate_composting_compliance(self.pibo, 2026, 1, tonnes, request,
                                              previous, previous_deferred, earlier, earlier_deferred)

    def test_ec_estimate_is_labelled_caller_asserted(self):
        result = self.estimate("12")
        self.assertEqual(result["composting_shortfall"], Decimal("3.000"))
        self.assertEqual(result["estimated_ec"], Decimal("15000"))
        self.assertEqual(result["report_status"], "PROVISIONAL_ESTIMATE_ONLY")
        self.assertEqual(result["verification_status"], "CALLER_ASSERTED_NOT_CHECKED")
        self.assertEqual(result["history_verification_status"], "CALLER_ASSERTED_NOT_CHECKED")

    def test_exact_five_percent_can_be_deferred(self):
        result = self.estimate("14.250", request=True)
        self.assertEqual(result["composting_shortfall"], Decimal("0.750"))
        self.assertTrue(result["estimated_deferred"])
        self.assertEqual(result["estimated_deferral_status"], "GRANTED")
        self.assertEqual(result["estimated_ec"], Decimal("0"))

    def test_recent_deferral_blocks_another_and_uses_previous_shortfall_multiplier(self):
        result = self.estimate("14.250", request=True, previous=True, previous_deferred=True)
        self.assertFalse(result["estimated_deferred"])
        self.assertEqual(result["estimated_deferral_status"], "ALREADY_USED_IN_WINDOW")
        self.assertEqual(result["estimated_ec"], Decimal("5625"))

    def test_over_five_percent_and_two_previous_shortfalls(self):
        result = self.estimate("12", request=True, previous=True, earlier=True)
        self.assertEqual(result["estimated_deferral_status"], "OVER_FIVE_PERCENT")
        self.assertEqual(result["estimated_ec"], Decimal("30000"))

    def test_no_shortfall_and_no_recorded_history(self):
        complete = self.estimate("15", request=True)
        self.assertEqual(complete["estimated_deferral_status"], "NO_SHORTFALL")
        self.assertEqual(complete["estimated_ec"], Decimal("0"))
        self.assertTrue(self.estimate("14.250", request=True)["estimated_deferred"])
        self.assertTrue(self.estimate("14.250", request=True)["estimated_deferred"])

    def test_invalid_history_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "deferred year"):
            self.estimate("12", previous_deferred=True)
        with self.assertRaisesRegex(ValueError, "true or false"):
            self.estimate("12", request=1)

    def test_command_example_and_missing_input(self):
        lines = (ROOT / "examples" / "composting_estimate.jsonl").read_text(encoding="utf-8").splitlines()
        result = run_commands(lines)
        self.assertFalse(any("error" in item for item in result), result)
        self.assertEqual(result[-1]["estimated_ec"], "15000")
        command = json.loads(lines[-1])
        del command["earlier_deferred"]
        self.assertIn("Missing field", run_commands(lines[:-1] + [json.dumps(command)])[-1]["error"])

    def test_estimate_does_not_enable_category_iv_year_end(self):
        lines = (ROOT / "examples" / "composting_estimate.jsonl").read_text(encoding="utf-8").splitlines()
        initialize = {"command": "INITIALIZE_RECYCLING_HISTORY", "pibo_id": "P1", "category": "IV",
                      "first_fy_start_year": 2026, "previous_shortfall": False, "previous_deferred": False,
                      "earlier_shortfall": False, "earlier_deferred": False}
        close = {"command": "CLOSE_RECYCLING_YEAR", "pibo_id": "P1", "category": "IV",
                 "fy_start_year": 2026, "on_date": "2027-03-31", "request_deferral": False}
        results = run_commands(lines + [json.dumps(initialize), json.dumps(close)])
        self.assertEqual(results[-3]["report_status"], "PROVISIONAL_ESTIMATE_ONLY")
        self.assertIn("error", results[-2])
        self.assertIn("error", results[-1])


if __name__ == "__main__":
    unittest.main()

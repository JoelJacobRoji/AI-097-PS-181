"""Keep a PIBO's allocated FY numbers consistent across years and categories."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def example():
    return [json.loads(line) for line in (ROOT / "examples" / "carry_forward_preview.jsonl").read_text(encoding="utf-8").splitlines()]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


class FYNumberingTests(unittest.TestCase):
    def test_rejects_wrong_next_year_without_using_certificate(self):
        commands = example()
        invalid = dict(commands[13], fy_number=2)
        results = run(commands[:12] + [invalid, commands[13], commands[14]])
        self.assertIn("advance by one", results[12]["error"])
        self.assertEqual(results[13]["carry_forward_applied"], "5.000")
        self.assertEqual(results[14]["applied_tonnes"], "45.000")

    def test_nonconsecutive_years_advance_by_the_number_of_years(self):
        commands = example()[:10]
        future = {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P1", "fy_start_year": 2029,
                  "fy_number": 5, "on_date": "2029-05-01"}
        invalid = dict(future, fy_number=4)
        results = run(commands + [invalid, future])
        self.assertIn("advance by one", results[-2]["error"])
        self.assertEqual(results[-1]["recycling_target"], "70.000")

    def test_calculations_and_overview_use_the_existing_anchor(self):
        commands = example()[:10]
        calculated = {"command": "CALCULATE_OBLIGATIONS", "pibo_id": "P1", "fy_start_year": 2029,
                      "fy_number": 5, "category": "II"}
        overview = {"command": "GET_COMPANY_OVERVIEW", "pibo_id": "P1", "fy_start_year": 2028, "fy_number": 3}
        results = run(commands + [dict(calculated, fy_number=4), calculated, overview])
        self.assertIn("advance by one", results[-3]["error"])
        self.assertEqual(results[-2]["recycling"], "70.000")
        self.assertIn("advance by one", results[-1]["error"])

    def test_different_pibos_do_not_share_an_anchor(self):
        commands = example()[:10]
        commands += [
            {"command": "REGISTER_PIBO", "id": "P2", "name": "Other", "type": "Producer"},
            {"command": "RECORD_QUANTITY", "pibo_id": "P2", "fy_start_year": 2025, "category": "II", "tonnes": "100"},
            {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P2", "fy_start_year": 2026,
             "fy_number": 1, "on_date": "2026-05-04"},
        ]
        results = run(commands)
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[-1]["recycling_target"], "30.000")

    def test_categories_in_the_same_year_share_the_number(self):
        commands = example()[:10]
        commands.append({"command": "RECORD_QUANTITY", "pibo_id": "P1", "fy_start_year": 2025,
                         "category": "III", "tonnes": "100"})
        allocation = {"command": "ALLOCATE_CATEGORY_III", "pibo_id": "P1", "fy_start_year": 2026,
                      "fy_number": 1, "on_date": "2026-05-04"}
        results = run(commands + [allocation, dict(allocation, fy_number=2)])
        self.assertIn("match existing allocations", results[-2]["error"])
        self.assertEqual(results[-1]["recycling_target"], "40.000")

    def test_estimates_and_shortfall_calculators_cannot_bypass_the_anchor(self):
        commands = example()[:10]
        bad_number = {"pibo_id": "P1", "fy_start_year": 2027, "fy_number": 1}
        requests = [
            {"command": "CALCULATE_RECYCLING_SHORTFALL", "category": "II", "verified_applied_tonnes": "0", **bad_number},
            {"command": "CALCULATE_COMPOSTING_SHORTFALL", "caller_verified_tonnes": "0", **bad_number},
            {"command": "ESTIMATE_COMPOSTING_COMPLIANCE", "caller_verified_tonnes": "0", "request_deferral": False,
             "previous_shortfall": False, "previous_deferred": False, "earlier_shortfall": False,
             "earlier_deferred": False, **bad_number},
        ]
        results = run(commands + requests)
        for result in results[-3:]:
            self.assertIn("advance by one", result["error"])

    def test_calculation_only_does_not_create_an_anchor(self):
        commands = example()[:4]
        commands += [
            {"command": "CALCULATE_OBLIGATIONS", "pibo_id": "P1", "fy_start_year": 2026, "fy_number": 2, "category": "II"},
            {"command": "CALCULATE_OBLIGATIONS", "pibo_id": "P1", "fy_start_year": 2027, "fy_number": 1, "category": "II"},
        ]
        results = run(commands)
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[-1]["recycling"], "30.000")


if __name__ == "__main__":
    unittest.main()

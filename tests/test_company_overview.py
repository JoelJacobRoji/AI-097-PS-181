"""Verify the provisional view across all four categories."""

import json
import unittest
from datetime import date
from pathlib import Path

from src.main import run_commands
from src.certificates.allocation import allocate_category_ii
from src.compliance.company_overview import get_company_overview
from src.compliance.pibo import Pibo


ROOT = Path(__file__).resolve().parents[1]


def commands_from(name):
    return [json.loads(line) for line in (ROOT / "examples" / name).read_text(encoding="utf-8").splitlines()]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


def overview(pibo="P1", year=2026, fy_number=1):
    return {"command": "GET_COMPANY_OVERVIEW", "pibo_id": pibo,
            "fy_start_year": year, "fy_number": fy_number}


class CompanyOverviewTests(unittest.TestCase):
    def test_combines_available_results_without_claiming_completion(self):
        results = run(commands_from("company_overview.jsonl"))
        self.assertFalse(any("error" in item for item in results), results)
        output = results[-1]
        self.assertEqual(output["report_status"], "PROVISIONAL_INCOMPLETE")
        self.assertEqual(output["categories"]["I"]["report"]["rc_target"], "30.000")
        self.assertEqual(output["categories"]["II"]["report"]["ec_payable"], "225000")
        self.assertEqual(output["categories"]["III"]["status"], "ALLOCATION_NOT_CLOSED")
        self.assertEqual(output["categories"]["III"]["report"]["shortfall"], "30.000")
        self.assertNotIn("ec_payable", output["categories"]["III"]["report"])
        self.assertEqual(output["categories"]["IV"]["composting_target"], "15.000")
        self.assertEqual(output["categories"]["IV"]["fulfilment_status"], "NOT_IMPLEMENTED")
        json.dumps(output)

    def test_missing_and_recorded_zero_are_not_equated(self):
        register = {"command": "REGISTER_PIBO", "id": "P1", "name": "Example", "type": "Producer"}
        zero = {"command": "RECORD_QUANTITY", "pibo_id": "P1", "fy_start_year": 2025,
                "category": "IV", "tonnes": "0"}
        results = run([register, overview(), zero, overview()])
        before, after = results[1], results[3]
        self.assertEqual(before["categories"]["IV"]["status"], "NO_EARLIER_QUANTITY")
        self.assertEqual(after["categories"]["IV"]["composting_target"], "0.000")
        self.assertEqual(after["categories"]["I"]["status"], "NO_ALLOCATION")
        self.assertEqual(after["categories"]["II"]["status"], "NO_CLOSED_REPORT")

    def test_fy_number_and_pibo_must_match(self):
        commands = commands_from("company_overview.jsonl")
        results = run(commands + [overview(fy_number=2), overview(pibo="UNKNOWN"), overview(fy_number=True)])
        self.assertIn("match existing allocations", results[-3]["error"])
        self.assertIn("not registered", results[-2]["error"])
        self.assertIn("positive whole", results[-1]["error"])

    def test_backfill_updates_later_view_not_earlier_snapshot(self):
        commands = commands_from("recycling_backfill.jsonl")
        results = run(commands[:15] + [overview(fy_number=2), commands[15], overview(fy_number=2)])
        before = results[15]["categories"]["II"]["report"]
        after = results[17]["categories"]["II"]["report"]
        self.assertEqual(before["remaining_shortfall"], "10.000")
        self.assertEqual(before["backfill_applications"], [])
        self.assertEqual(after["remaining_shortfall"], "0")
        self.assertEqual(after["refund_due_unrounded"], "56250.00")

    def test_open_report_detects_inconsistent_application_log(self):
        pibo = Pibo("P1", "Example", "Producer")
        pibo.record_quantity(2025, "II", "100")
        states = {}
        allocate_category_ii(pibo, {}, 2026, 1, date(2026, 5, 1), states)
        states[("P1", 2026, "II")]["applications"].append({"tonnes": "1"})
        with self.assertRaisesRegex(ValueError, "do not match"):
            get_company_overview(pibo, 2026, 1, states, {})

    def test_results_do_not_mix_pibos(self):
        commands = commands_from("company_overview.jsonl")
        commands += [{"command": "REGISTER_PIBO", "id": "P2", "name": "Second", "type": "Producer"},
                     overview(pibo="P2")]
        result = run(commands)[-1]
        self.assertEqual(result["categories"]["I"]["status"], "NO_ALLOCATION")
        self.assertEqual(result["categories"]["II"]["status"], "NO_CLOSED_REPORT")
        self.assertEqual(result["categories"]["IV"]["status"], "NO_EARLIER_QUANTITY")


if __name__ == "__main__":
    unittest.main()

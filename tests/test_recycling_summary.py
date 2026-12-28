"""Exercise the provisional combined recycling report."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def example(name):
    return (ROOT / "examples" / name).read_text(encoding="utf-8").splitlines()


def summary(pibo_id="P1", year=2026):
    return json.dumps({"command": "GET_RECYCLING_SUMMARY", "pibo_id": pibo_id, "fy_start_year": year})


class RecyclingSummaryTests(unittest.TestCase):
    def test_missing_report_is_not_treated_as_zero(self):
        results = run_commands(example("recycling_summary.jsonl"))
        self.assertFalse(any("error" in item for item in results), results)
        partial, full = results[10], results[12]
        self.assertEqual(partial["categories"]["III"], {"status": "NO_CLOSED_REPORT"})
        self.assertEqual(partial["categories"]["II"]["report"]["ec_payable"], "225000")
        self.assertEqual(full["categories"]["III"]["report"]["ec_payable"], "300000")
        self.assertEqual(full["report_status"], "PROVISIONAL")
        self.assertEqual(full["scope"], "CATEGORY_II_AND_III_RECYCLING_ONLY")

    def test_backfill_is_reflected_without_changing_earlier_summary(self):
        commands = example("recycling_backfill.jsonl")
        results = run_commands(commands[:15] + [summary(), commands[15], summary()])
        before = results[15]["categories"]["II"]["report"]
        after = results[17]["categories"]["II"]["report"]
        self.assertEqual(before["remaining_shortfall"], "10.000")
        self.assertEqual(before["backfill_applications"], [])
        self.assertEqual(after["remaining_shortfall"], "0")
        self.assertEqual(after["refund_due_unrounded"], "56250.00")

    def test_reject_invalid_input_and_keep_pibos_separate(self):
        commands = example("recycling_summary.jsonl")
        commands += [json.dumps({"command": "REGISTER_PIBO", "id": "P2", "name": "Second", "type": "Producer"}),
                     summary("P2"), summary("UNKNOWN"), summary(year=True)]
        results = run_commands(commands)
        self.assertEqual(results[-3]["categories"]["II"]["status"], "NO_CLOSED_REPORT")
        self.assertIn("not registered", results[-2]["error"])
        self.assertIn("supported year", results[-1]["error"])


if __name__ == "__main__":
    unittest.main()

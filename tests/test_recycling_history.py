"""Check chronological recycling histories and EC payment balances."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def example(name):
    return [json.loads(line) for line in (ROOT / "examples" / name).read_text(encoding="utf-8").splitlines()]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


class RecyclingHistoryTests(unittest.TestCase):
    def test_history_shows_prior_flags_and_payment_progress(self):
        results = run(example("recycling_history.jsonl"))
        self.assertFalse(any("error" in result for result in results), results)
        initial, partial, paid = results[16], results[18], results[20]
        self.assertEqual(initial["prior_history_source"], "CALLER_SUPPLIED")
        self.assertEqual([item["fy_start_year"] for item in initial["prior_history"]], [2024, 2025])
        self.assertEqual([item["fy_start_year"] for item in initial["closed_years"]], [2026, 2027])
        first, second = initial["closed_years"]
        self.assertEqual(first["payment_status"], "NO_EC_DUE_DEFERRED")
        self.assertEqual((second["payment_status"], second["ec_outstanding"]), ("UNPAID", "22500"))
        self.assertEqual((partial["closed_years"][1]["payment_status"], partial["closed_years"][1]["ec_outstanding"]),
                         ("PARTIALLY_PAID", "12500"))
        self.assertEqual((paid["closed_years"][1]["payment_status"], paid["closed_years"][1]["ec_outstanding"]),
                         ("PAID", "0"))
        self.assertEqual(second["payments"], [])
        self.assertEqual(initial["report_status"], "PROVISIONAL_RECYCLING_HISTORY")
        json.dumps(paid)

    def test_refund_due_is_separate_from_ec_outstanding(self):
        commands = example("partial_backfill.jsonl")
        commands.append({"command": "GET_RECYCLING_HISTORY", "pibo_id": "P1", "category": "II"})
        results = run(commands)
        self.assertFalse(any("error" in item for item in results), results)
        report = results[-1]["closed_years"][0]
        self.assertEqual(report["payment_status"], "PAID")
        self.assertEqual(report["ec_outstanding"], "0")
        self.assertEqual(report["refund_due_unrounded"], "45000.00")

    def test_uninitialised_or_empty_history_is_not_fabricated(self):
        commands = [
            {"command": "REGISTER_PIBO", "id": "P1", "name": "Example", "type": "Producer"},
            {"command": "GET_RECYCLING_HISTORY", "pibo_id": "P1", "category": "I"},
            {"command": "INITIALIZE_RECYCLING_HISTORY", "pibo_id": "P1", "category": "I",
             "first_fy_start_year": 2026, "previous_shortfall": False, "previous_deferred": False,
             "earlier_shortfall": False, "earlier_deferred": False},
            {"command": "GET_RECYCLING_HISTORY", "pibo_id": "P1", "category": "I"},
        ]
        results = run(commands)
        self.assertIn("Initialize", results[1]["error"])
        self.assertEqual(results[3]["closed_years"], [])
        self.assertEqual(len(results[3]["prior_history"]), 2)

    def test_no_ec_due_without_deferral_is_distinct(self):
        commands = example("category_i_year_end.jsonl")
        commands[8]["tonnes"] = "40"
        report = run(commands[:15])[-1]
        self.assertEqual(report["shortfall"], "0.000")
        self.assertEqual(report["payment_status"], "NO_EC_DUE")
        self.assertEqual(report["ec_outstanding"], "0")


if __name__ == "__main__":
    unittest.main()

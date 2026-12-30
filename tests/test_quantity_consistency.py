"""Protect allocated obligations from later historical data changes."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


def record(year, category, tonnes, pibo="P1"):
    return {"command": "RECORD_QUANTITY", "pibo_id": pibo,
            "fy_start_year": year, "category": category, "tonnes": tonnes}


class QuantityConsistencyTests(unittest.TestCase):
    def test_new_history_cannot_change_an_allocated_target(self):
        lines = (ROOT / "examples" / "quantity_consistency.jsonl").read_text(encoding="utf-8").splitlines()
        results = run_commands(lines)
        self.assertIn("change an existing allocated obligation", results[3]["error"])
        self.assertEqual(results[4]["target_base"], "100.000")
        self.assertEqual(results[4]["recycling"], "40.000")
        self.assertEqual(results[5]["status"], "recorded")

    def test_closed_year_is_also_protected(self):
        commands = [
            {"command": "REGISTER_PIBO", "id": "P1", "name": "Example", "type": "Producer"},
            record(2025, "II", "100"),
            {"command": "INITIALIZE_RECYCLING_HISTORY", "pibo_id": "P1", "category": "II",
             "first_fy_start_year": 2026, "previous_shortfall": False, "previous_deferred": False,
             "earlier_shortfall": False, "earlier_deferred": False},
            {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P1", "fy_start_year": 2026,
             "fy_number": 2, "on_date": "2026-05-01"},
            {"command": "CLOSE_RECYCLING_YEAR", "pibo_id": "P1", "category": "II", "fy_start_year": 2026,
             "on_date": "2027-03-31", "request_deferral": False},
            record(2024, "II", "200"),
            {"command": "GET_RECYCLING_YEAR_REPORT", "pibo_id": "P1", "category": "II", "fy_start_year": 2026},
        ]
        results = run(commands)
        self.assertIn("change an existing allocated obligation", results[5]["error"])
        self.assertEqual(results[6]["target"], "40.000")
        self.assertEqual(results[6]["ec_payable"], "300000")

    def test_irrelevant_history_and_other_category_can_be_recorded(self):
        lines = (ROOT / "examples" / "quantity_consistency.jsonl").read_text(encoding="utf-8").splitlines()
        commands = [json.loads(line) for line in lines[:3]]
        commands += [record(2023, "II", "900"), record(2024, "IV", "5")]
        results = run(commands)
        self.assertEqual(results[-2]["status"], "recorded")
        self.assertEqual(results[-1]["status"], "recorded")

    def test_same_rounded_target_does_not_hide_changed_base(self):
        commands = [
            {"command": "REGISTER_PIBO", "id": "P1", "name": "Example", "type": "Producer"},
            record(2025, "II", "0.002"),
            {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P1", "fy_start_year": 2026,
             "fy_number": 1, "on_date": "2026-05-01"},
            record(2024, "II", "0.004"),
        ]
        results = run(commands)
        self.assertEqual(results[2]["recycling_target"], "0.001")
        self.assertIn("change an existing allocated obligation", results[3]["error"])

    def test_category_i_target_is_protected(self):
        commands = [json.loads(line) for line in (ROOT / "examples" / "category_i_report.jsonl").read_text(encoding="utf-8").splitlines()]
        commands = [command for command in commands
                    if not (command["command"] == "RECORD_QUANTITY" and command["fy_start_year"] == 2024)]
        commands.append(record(2024, "I", "200"))
        results = run(commands)
        self.assertIn("change an existing allocated obligation", results[-1]["error"])


if __name__ == "__main__":
    unittest.main()

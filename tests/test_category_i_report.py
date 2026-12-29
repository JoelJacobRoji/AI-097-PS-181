"""Verify Category I allocation reporting and its application audit."""

import json
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.compliance.category_i_report import get_category_i_report
from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


class CategoryIReportTests(unittest.TestCase):
    def test_report_separates_rc_and_recycling_applications(self):
        lines = (ROOT / "examples" / "category_i_report.jsonl").read_text(encoding="utf-8").splitlines()
        results = run_commands(lines)
        self.assertFalse(any("error" in item for item in results), results)
        report = results[-1]
        self.assertEqual((report["rc_target"], report["rc_applied"], report["rc_shortfall"]),
                         ("30.000", "30.000", "0.000"))
        self.assertEqual((report["recycling_target"], report["recycling_applied"], report["recycling_shortfall"]),
                         ("50.000", "40.000", "10.000"))
        self.assertEqual([(entry["certificate_id"], entry["purpose"], entry["tonnes"])
                          for entry in report["applications"]],
                         [("RC1", "RC", "30.000"), ("RC1", "RECYCLING", "10.000"),
                          ("PLAIN1", "RECYCLING", "30.000")])

    def test_report_requires_existing_allocation_and_correct_pibo(self):
        commands = [
            {"command": "REGISTER_PIBO", "id": "P1", "name": "Example", "type": "Producer"},
            {"command": "GET_CATEGORY_I_ALLOCATION_REPORT", "pibo_id": "P1", "fy_start_year": 2026},
            {"command": "GET_CATEGORY_I_ALLOCATION_REPORT", "pibo_id": "P2", "fy_start_year": 2026},
            {"command": "GET_CATEGORY_I_ALLOCATION_REPORT", "pibo_id": "P1", "fy_start_year": True},
        ]
        results = run_commands([json.dumps(command) for command in commands])
        self.assertIn("Run Category I allocation", results[1]["error"])
        self.assertIn("not registered", results[2]["error"])
        self.assertIn("supported year", results[3]["error"])

    def test_report_is_copied_and_checks_each_purpose_total(self):
        state = {"last_date": date(2026, 6, 1), "rc_target": Decimal("5"),
                 "rc_applied": Decimal("5"), "recycling_target": Decimal("10"),
                 "recycling_applied": Decimal("2"), "carried_applied": Decimal("0"),
                 "rule_evaluations": [{"rule_id": "BR-04", "event": "RC_FIRST_PASS"}],
                 "applications": [{"purpose": "RC", "tonnes": "5", "certificate_id": "C1"},
                                  {"purpose": "RECYCLING", "tonnes": "2", "certificate_id": "C1"}]}
        states = {("P1", 2026, "I"): state}
        report = get_category_i_report("P1", 2026, states)
        report["applications"][0]["tonnes"] = "0"
        report["rule_evaluations"][0]["rule_id"] = "CHANGED"
        self.assertEqual(state["applications"][0]["tonnes"], "5")
        self.assertEqual(state["rule_evaluations"][0]["rule_id"], "BR-04")
        state["applications"][0]["tonnes"] = "4"
        with self.assertRaisesRegex(ValueError, "do not match"):
            get_category_i_report("P1", 2026, states)


if __name__ == "__main__":
    unittest.main()

import json
import unittest
from pathlib import Path

from src.main import run_commands


class ApplicationAuditTests(unittest.TestCase):
    def test_repeated_allocations_are_recorded_once_in_order(self):
        root = Path(__file__).resolve().parent.parent
        lines = (root / "examples/category_ii_allocation.jsonl").read_text(encoding="utf-8").splitlines()
        history = {"command": "INITIALIZE_RECYCLING_HISTORY", "pibo_id": "P1", "category": "II",
                   "first_fy_start_year": 2026, "previous_shortfall": False, "previous_deferred": False,
                   "earlier_shortfall": False, "earlier_deferred": False}
        close = {"command": "CLOSE_RECYCLING_YEAR", "pibo_id": "P1", "category": "II",
                 "fy_start_year": 2026, "on_date": "2027-03-31", "request_deferral": False}
        report = {"command": "GET_RECYCLING_YEAR_REPORT", "pibo_id": "P1", "category": "II", "fy_start_year": 2026}
        results = run_commands([lines[0], json.dumps(history), *lines[1:], json.dumps(close), json.dumps(report)])
        output = results[-1]
        self.assertEqual([(entry["certificate_id"], entry["tonnes"]) for entry in output["applications"]],
                         [("C2", "20.000"), ("C1", "20.000")])
        self.assertEqual(output["applied"], "40.000")
        self.assertEqual(output["shortfall"], "0.000")
        self.assertEqual(output["refunds_status"], "NOT_YET_CALCULATED")

    def test_report_before_close_is_rejected(self):
        lines = [
            '{"command":"REGISTER_PIBO","id":"P1","name":"Example","type":"Producer"}',
            '{"command":"INITIALIZE_RECYCLING_HISTORY","pibo_id":"P1","category":"II","first_fy_start_year":2026,"previous_shortfall":false,"previous_deferred":false,"earlier_shortfall":false,"earlier_deferred":false}',
            '{"command":"GET_RECYCLING_YEAR_REPORT","pibo_id":"P1","category":"II","fy_start_year":2026}',
        ]
        self.assertEqual(run_commands(lines)[-1]["error"], "No closed recycling year exists for this FY")

    def test_report_preserves_cross_category_source_and_ec(self):
        root = Path(__file__).resolve().parent.parent
        lines = (root / "examples/cross_category.jsonl").read_text(encoding="utf-8").splitlines()
        history = {"command": "INITIALIZE_RECYCLING_HISTORY", "pibo_id": "P1", "category": "II",
                   "first_fy_start_year": 2026, "previous_shortfall": False, "previous_deferred": False,
                   "earlier_shortfall": False, "earlier_deferred": False}
        close = {"command": "CLOSE_RECYCLING_YEAR", "pibo_id": "P1", "category": "II",
                 "fy_start_year": 2026, "on_date": "2027-03-31", "request_deferral": False}
        report = {"command": "GET_RECYCLING_YEAR_REPORT", "pibo_id": "P1", "category": "II", "fy_start_year": 2026}
        output = run_commands([lines[0], json.dumps(history), *lines[1:], json.dumps(close), json.dumps(report)])[-1]
        self.assertEqual(output["cross_category_applied"], "20.000")
        self.assertEqual(output["applications"][1]["source_category"], "I")
        self.assertEqual(output["applications"][1]["tonnes"], "20.000")
        self.assertEqual(output["shortfall"], "10.000")
        self.assertEqual(output["ec_payable"], "75000")

    def test_category_iii_report_includes_eol_application(self):
        root = Path(__file__).resolve().parent.parent
        lines = (root / "examples/category_iii_allocation.jsonl").read_text(encoding="utf-8").splitlines()
        history = {"command": "INITIALIZE_RECYCLING_HISTORY", "pibo_id": "P1", "category": "III",
                   "first_fy_start_year": 2026, "previous_shortfall": False, "previous_deferred": False,
                   "earlier_shortfall": False, "earlier_deferred": False}
        close = {"command": "CLOSE_RECYCLING_YEAR", "pibo_id": "P1", "category": "III",
                 "fy_start_year": 2026, "on_date": "2027-03-31", "request_deferral": False}
        report = {"command": "GET_RECYCLING_YEAR_REPORT", "pibo_id": "P1", "category": "III", "fy_start_year": 2026}
        output = run_commands([lines[0], json.dumps(history), *lines[1:], json.dumps(close), json.dumps(report)])[-1]
        self.assertEqual(output["eol_applied"], "40.000")
        self.assertEqual(output["applications"][1]["certificate_type"], "EOL")
        self.assertEqual(output["applications"][1]["tonnes"], "40.000")


if __name__ == "__main__":
    unittest.main()

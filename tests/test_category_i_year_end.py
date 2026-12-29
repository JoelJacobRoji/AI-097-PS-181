"""Exercise Category I year-end when recycled-content is satisfied."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def example():
    return [json.loads(line) for line in (ROOT / "examples" / "category_i_year_end.jsonl").read_text(encoding="utf-8").splitlines()]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


class CategoryIYearEndTests(unittest.TestCase):
    def test_close_payment_backfill_and_current_year_do_not_double_count(self):
        results = run(example())
        self.assertFalse(any("error" in item for item in results), results)
        closed, backfill, current = results[14], results[19], results[20]
        self.assertEqual((closed["rc_target"], closed["rc_applied"], closed["rc_shortfall"]),
                         ("30.000", "30.000", "0.000"))
        self.assertEqual((closed["target"], closed["applied"], closed["shortfall"]),
                         ("50.000", "40.000", "10.000"))
        self.assertEqual(closed["ec_payable"], "50000")
        self.assertEqual([entry["purpose"] for entry in closed["applications"]], ["RC", "RECYCLING", "RECYCLING"])
        self.assertEqual(backfill["refund_due_unrounded"], "37500.00")
        self.assertEqual(backfill["remaining_shortfall"], "0")
        self.assertEqual(current["recycling_applied"], "0.000")
        self.assertEqual(results[-1]["categories"]["I"]["status"], "CLOSED")
        self.assertEqual(results[-1]["categories"]["I"]["report"]["remaining_shortfall"], "0")

    def test_rc_shortfall_blocks_close_without_locking_allocation(self):
        commands = example()
        commands[7]["tonnes"] = "20"
        rc_status = {"command": "GET_CATEGORY_I_ALLOCATION_REPORT", "pibo_id": "P1", "fy_start_year": 2026}
        results = run(commands[:15] + [rc_status])
        self.assertIn("RC shortfall needs clarification", results[14]["error"])
        self.assertEqual(results[15]["rc_shortfall"], "10.000")
        self.assertFalse(results[15]["year_closed"])

        repair = [
            {"command": "ISSUE_CERTIFICATE", "id": "RC2", "processor_id": "R1", "category": "I",
             "tonnes": "10", "type": "RECYCLING", "rc_flag": True, "generation_date": "2026-05-05"},
            {"command": "LIST_CERTIFICATE", "certificate_id": "RC2", "on_date": "2026-05-05"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "RC2", "buyer_id": "P1",
             "on_date": "2026-05-05", "trade_value": "10000"},
            dict(commands[13], on_date="2026-05-05"), commands[14],
        ]
        repaired = run(commands[:15] + repair)
        self.assertEqual(repaired[-1]["rc_shortfall"], "0.000")
        self.assertEqual(repaired[-1]["ec_payable"], "100000")

    def test_rc_shortfall_blocks_close_even_if_recycling_target_is_met(self):
        commands = example()
        commands[7]["tonnes"] = "20"
        commands[8]["tonnes"] = "50"
        report = {"command": "GET_CATEGORY_I_ALLOCATION_REPORT", "pibo_id": "P1", "fy_start_year": 2026}
        history = {"command": "GET_RECYCLING_HISTORY", "pibo_id": "P1", "category": "I"}
        results = run(commands[:15] + [report, history])
        self.assertIn("RC shortfall needs clarification", results[14]["error"])
        self.assertEqual(results[15]["rc_shortfall"], "10.000")
        self.assertEqual(results[15]["recycling_shortfall"], "0.000")
        self.assertFalse(results[15]["year_closed"])
        self.assertEqual(results[16]["closed_years"], [])

    def test_closed_year_rejects_later_allocation_and_keeps_allocation_date(self):
        commands = example()
        allocate_again = dict(commands[13], on_date="2027-03-31")
        report = {"command": "GET_CATEGORY_I_ALLOCATION_REPORT", "pibo_id": "P1", "fy_start_year": 2026}
        results = run(commands[:15] + [allocate_again, report])
        self.assertIn("already closed", results[15]["error"])
        self.assertTrue(results[16]["year_closed"])
        self.assertEqual(results[16]["last_allocation_date"], "2026-05-04")

    def test_category_i_rc_certificate_not_used_for_backfill_yet(self):
        commands = example()
        commands[16]["rc_flag"] = True
        results = run(commands[:20])
        self.assertIn("Insufficient eligible", results[19]["error"])

    def test_category_i_zero_shortfall_does_not_charge_ec(self):
        commands = example()
        commands[8]["tonnes"] = "40"
        results = run(commands[:15])
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[-1]["shortfall"], "0.000")
        self.assertEqual(results[-1]["ec_payable"], "0")

    def test_deferral_window_and_ec_multiplier_across_two_years(self):
        commands = example()[:7]
        for year, fy_number, plain in ((2026, 1, "48"), (2027, 2, "58")):
            for identifier, amount, rc in ((f"RC-{year}", "30", True), (f"P-{year}", plain, False)):
                commands.extend([
                    {"command": "ISSUE_CERTIFICATE", "id": identifier, "processor_id": "R1", "category": "I",
                     "tonnes": amount, "type": "RECYCLING", "rc_flag": rc, "generation_date": f"{year}-05-01"},
                    {"command": "LIST_CERTIFICATE", "certificate_id": identifier, "on_date": f"{year}-05-01"},
                    {"command": "TRANSFER_CERTIFICATE", "certificate_id": identifier, "buyer_id": "P1",
                     "on_date": f"{year}-05-01", "trade_value": "100"},
                ])
            commands.extend([
                {"command": "ALLOCATE_CATEGORY_I", "pibo_id": "P1", "fy_start_year": year,
                 "fy_number": fy_number, "on_date": f"{year}-05-02"},
                {"command": "CLOSE_RECYCLING_YEAR", "pibo_id": "P1", "category": "I",
                 "fy_start_year": year, "on_date": f"{year + 1}-03-31", "request_deferral": True},
            ])
        results = run(commands)
        self.assertFalse(any("error" in item for item in results), results)
        closed = [item for item in results if "deferral_status" in item]
        self.assertEqual((closed[0]["shortfall"], closed[0]["deferral_status"], closed[0]["ec_payable"]),
                         ("2.000", "GRANTED", "0"))
        self.assertEqual((closed[1]["shortfall"], closed[1]["deferral_status"], closed[1]["ec_payable"]),
                         ("2.000", "ALREADY_USED_IN_WINDOW", "15000"))


if __name__ == "__main__":
    unittest.main()

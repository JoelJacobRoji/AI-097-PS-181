"""Exercise payment, full back-fulfilment and shared certificate balances."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


class BackfillFlowTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "recycling_backfill.jsonl"
        self.commands = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def run_flow(self, commands):
        return run_commands([json.dumps(command) for command in commands])

    def use_category_iii(self):
        for command in self.commands:
            if command.get("category") == "II":
                command["category"] = "III"
            if command["command"] == "ALLOCATE_CATEGORY_II":
                command["command"] = "ALLOCATE_CATEGORY_III"
        self.commands[11]["amount"] = "100000"

    def test_full_backfill_does_not_reuse_tonnes(self):
        results = self.run_flow(self.commands)
        self.assertFalse(any("error" in result for result in results), results)
        report, current = results[15], results[16]
        self.assertEqual(report["ec_paid"], "75000")
        self.assertEqual(report["backfilled_tonnes"], "10.000")
        self.assertEqual(report["refund_due_unrounded"], "56250.00")
        self.assertEqual(report["backfill_applications"][0]["certificate_id"], "C2")
        self.assertEqual(results[10]["payments"], [])
        self.assertEqual(results[10]["backfill_applications"], [])
        self.assertEqual(current["total_applied"], "0.000")
        self.assertEqual(results[-1]["applications"][0]["certificate_id"], "C1")

    def test_only_remaining_certificate_balance_can_meet_current_target(self):
        self.commands[12]["tonnes"] = "15"
        status = {"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C2", "on_date": "2027-04-04"}
        results = self.run_flow(self.commands[:17] + [status])
        self.assertFalse(any("error" in result for result in results), results)
        self.assertEqual(results[15]["backfill_applications"][0]["tonnes"], "10.000")
        self.assertEqual(results[16]["total_applied"], "5.000")
        self.assertEqual(results[16]["newly_applied"][0]["certificate_id"], "C2")
        self.assertEqual(results[17]["applied_tonnes"], "15.000")
        self.assertEqual(results[17]["unused_valid_tonnes"], "0.000")

    def test_full_payment_required_and_failed_attempt_does_not_consume(self):
        self.commands[11]["amount"] = "30000"
        results = self.run_flow(self.commands)
        self.assertIn("Full EC payment", results[15]["error"])
        self.assertEqual(results[16]["total_applied"], "10.000")
        self.assertEqual(results[-1]["remaining_shortfall"], "10.000")

    def test_partial_payments_and_overpayment(self):
        self.commands[11]["amount"] = "30000"
        extra = dict(self.commands[11], amount="50000")
        final_payment = dict(self.commands[11], amount="45000")
        self.commands[12:12] = [extra, final_payment]
        results = self.run_flow(self.commands)
        self.assertIn("exceed", results[12]["error"])
        self.assertEqual(results[13]["ec_paid"], "75000")
        self.assertEqual(results[17]["refund_due_unrounded"], "56250.00")

    def test_insufficient_tonnes_rejected_without_consumption(self):
        self.commands[12]["tonnes"] = "9"
        results = self.run_flow(self.commands)
        self.assertIn("Insufficient", results[15]["error"])
        self.assertEqual(results[16]["total_applied"], "9.000")

    def test_valid_previous_fy_certificate_is_not_used_for_backfill(self):
        attempt = dict(self.commands[15], on_date="2028-04-04")
        status = {"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C2", "on_date": "2028-04-04"}
        report = self.commands[-1]
        results = self.run_flow(self.commands[:15] + [attempt, status, report])
        self.assertIn("Insufficient eligible", results[15]["error"])
        self.assertTrue(results[16]["date_and_capacity_valid"])
        self.assertEqual(results[16]["applied_tonnes"], "0.000")
        self.assertEqual(results[16]["unused_valid_tonnes"], "10.000")
        self.assertEqual(results[17]["remaining_shortfall"], "10.000")
        self.assertEqual(results[17]["backfill_applications"], [])
        self.assertIsNone(results[17]["refund_due_unrounded"])

    def test_duplicate_and_backdated_events_rejected(self):
        self.commands.insert(16, dict(self.commands[15]))
        self.commands.insert(17, dict(self.commands[11], on_date="2027-04-03", amount="1"))
        results = self.run_flow(self.commands)
        self.assertIn("no remaining", results[16]["error"])
        self.assertIn("date order", results[17]["error"])

    def test_one_year_anniversary_backfill_uses_75_percent(self):
        for index in (12, 13, 14):
            self.commands[index]["generation_date" if index == 12 else "on_date"] = "2028-03-31"
        self.commands[15]["on_date"] = "2028-03-31"
        results = self.run_flow(self.commands[:16] + [self.commands[-1]])
        self.assertFalse(any("error" in result for result in results), results)
        self.assertEqual(results[15]["refund_due_unrounded"], "56250.00")
        self.assertEqual(results[16]["backfill_applications"][0]["tonnes"], "10.000")
        self.assertEqual(results[16]["remaining_shortfall"], "0")

    def test_category_iii_backfill_and_current_year_share_balances(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "category_iii_backfill.jsonl"
        self.commands = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        results = self.run_flow(self.commands)
        self.assertFalse(any("error" in result for result in results), results)
        self.assertEqual(results[10]["shortfall"], "10.000")
        self.assertEqual(results[10]["ec_payable"], "100000")
        self.assertEqual(results[15]["refund_due_unrounded"], "75000.00")
        self.assertEqual(results[15]["backfill_applications"][0]["source_category"], "III")
        self.assertEqual(results[16]["total_applied"], "0.000")

    def test_category_iii_does_not_use_other_category_for_backfill(self):
        for category, cert_type in (("II", "RECYCLING"), ("III", "EOL")):
            with self.subTest(category=category, cert_type=cert_type):
                self.setUp()
                self.use_category_iii()
                self.commands[12]["category"] = category
                self.commands[12]["type"] = cert_type
                if cert_type == "EOL":
                    self.commands[12]["rc_flag"] = True
                results = self.run_flow(self.commands)
                self.assertIn("Insufficient", results[15]["error"])
                self.assertEqual(results[-1]["backfill_applications"], [])
                self.assertEqual(results[-1]["remaining_shortfall"], "10.000")
                if cert_type == "EOL":
                    self.assertEqual(results[16]["eol_applied"], "0.000")

    def test_category_iii_eol_backfill_uses_remaining_old_limit(self):
        self.use_category_iii()
        self.commands[12]["type"] = "EOL"
        results = self.run_flow(self.commands)
        self.assertFalse(any("error" in result for result in results), results)
        self.assertEqual(results[15]["backfill_applications"][0]["certificate_type"], "EOL")
        self.assertEqual(results[15]["backfilled_tonnes"], "10.000")
        self.assertEqual(results[15]["refund_due_unrounded"], "75000.00")
        self.assertEqual(results[16]["total_applied"], "0.000")

    def test_eol_cap_counts_original_and_partial_backfill_without_overuse(self):
        self.use_category_iii()
        self.commands[6]["tonnes"] = "10"
        self.commands[6]["type"] = "EOL"
        self.commands[11]["amount"] = "300000"
        self.commands[12]["type"] = "EOL"
        self.commands[15]["tonnes"] = "6"
        another = dict(self.commands[15], tonnes="4")
        status = {"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C2", "on_date": "2027-04-04"}
        results = self.run_flow(self.commands[:16] + [another, status, self.commands[-1]])
        self.assertEqual(results[10]["eol_applied"], "10.000")
        self.assertEqual(results[15]["backfilled_tonnes"], "6.000")
        self.assertIn("Insufficient eligible", results[16]["error"])
        self.assertEqual(results[17]["applied_tonnes"], "6.000")
        self.assertEqual(results[17]["unused_valid_tonnes"], "4.000")
        self.assertEqual(results[18]["remaining_shortfall"], "24.000")
        self.assertIsNone(results[18]["refund_due_unrounded"])

    def test_remaining_eol_and_recycling_can_together_complete_old_shortfall(self):
        self.use_category_iii()
        self.commands[6].update(tonnes="10", type="EOL")
        self.commands[11]["amount"] = "300000"
        self.commands[12]["type"] = "EOL"
        extra = [
            {"command": "ISSUE_CERTIFICATE", "id": "C3", "processor_id": "R1", "category": "III",
             "tonnes": "24", "type": "RECYCLING", "rc_flag": False, "generation_date": "2027-04-03"},
            {"command": "LIST_CERTIFICATE", "certificate_id": "C3", "on_date": "2027-04-03"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "C3", "buyer_id": "P1",
             "on_date": "2027-04-03", "trade_value": "24000"},
        ]
        results = self.run_flow(self.commands[:15] + extra + self.commands[15:])
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual([(entry["certificate_id"], entry["tonnes"]) for entry in results[18]["backfill_applications"]],
                         [("C2", "6.000"), ("C3", "24.000")])
        self.assertEqual(results[18]["refund_due_unrounded"], "225000.00")
        self.assertEqual(results[19]["total_applied"], "4.000")
        self.assertEqual(results[19]["newly_applied"][0]["certificate_id"], "C2")


if __name__ == "__main__":
    unittest.main()

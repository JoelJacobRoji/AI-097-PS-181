"""Exercise the provisional full fulfilment of deferred recycling shortfalls."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def example(name="deferred_fulfilment.jsonl"):
    return [json.loads(line) for line in (ROOT / "examples" / name).read_text(encoding="utf-8").splitlines()]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


class DeferredFulfilmentTests(unittest.TestCase):
    def test_deferred_shortfall_is_fulfilled_without_reusing_tonnes(self):
        results = run(example())
        self.assertFalse(any("error" in item for item in results), results)
        closed, fulfilled, current, final = results[10], results[14], results[15], results[16]
        self.assertEqual((closed["shortfall"], closed["deferred"], closed["ec_payable"]), ("2.000", True, "0"))
        self.assertEqual((fulfilled["deferred_fulfilled_tonnes"], fulfilled["remaining_shortfall"]), ("2.000", "0"))
        self.assertEqual(fulfilled["deferred_applications"][0]["certificate_id"], "C2")
        self.assertIsNone(fulfilled["refund_due_unrounded"])
        self.assertEqual(current["total_applied"], "0.000")
        self.assertEqual(final["shortfall"], "2.000")
        self.assertEqual(closed["deferred_applications"], [])
        self.assertEqual(final["rule_evaluations"][-1]["event"], "DEFERRED_FULFILMENT")

    def test_insufficient_certificates_leave_balances_unchanged(self):
        commands = example()
        commands[11]["tonnes"] = "1"
        results = run(commands)
        self.assertIn("Insufficient eligible", results[14]["error"])
        self.assertEqual(results[15]["total_applied"], "1.000")
        self.assertEqual(results[-1]["remaining_shortfall"], "2.000")

    def test_non_deferred_shortfall_cannot_use_this_operation(self):
        commands = example()
        commands[10]["request_deferral"] = False
        results = run(commands)
        self.assertIn("Only a deferred", results[14]["error"])
        self.assertEqual(results[15]["total_applied"], "2.000")

    def test_duplicate_and_backdated_fulfilment_are_rejected(self):
        commands = example()
        commands.insert(15, dict(commands[14]))
        commands.insert(16, dict(commands[14], on_date="2027-05-03"))
        results = run(commands)
        self.assertIn("no remaining", results[15]["error"])
        self.assertIn("date order", results[16]["error"])

    def test_settling_does_not_erase_prior_deferral_or_shortfall(self):
        commands = example()[:15]
        commands.extend([
            {"command": "ISSUE_CERTIFICATE", "id": "C3", "processor_id": "R1", "category": "II",
             "tonnes": "48", "type": "RECYCLING", "rc_flag": False, "generation_date": "2027-05-04"},
            {"command": "LIST_CERTIFICATE", "certificate_id": "C3", "on_date": "2027-05-04"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "C3", "buyer_id": "P1",
             "on_date": "2027-05-04", "trade_value": "48000"},
            {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P1", "fy_start_year": 2027,
             "fy_number": 3, "on_date": "2027-05-04"},
            {"command": "CLOSE_RECYCLING_YEAR", "pibo_id": "P1", "category": "II",
             "fy_start_year": 2027, "on_date": "2028-03-31", "request_deferral": True},
        ])
        results = run(commands)
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[-1]["deferral_status"], "ALREADY_USED_IN_WINDOW")
        self.assertEqual(results[-1]["ec_payable"], "22500")

    def test_current_fy_certificate_requirement_is_provisional(self):
        commands = example()
        commands[11]["generation_date"] = "2027-04-01"
        commands[12]["on_date"] = "2027-04-01"
        commands[13]["on_date"] = "2027-04-01"
        commands[14]["on_date"] = "2028-05-04"
        results = run(commands[:15] + [commands[-1]])
        self.assertIn("Insufficient eligible", results[14]["error"])
        self.assertEqual(results[-1]["deferred_applications"], [])

    def test_category_i_deferred_recycling_is_separate_from_rc(self):
        commands = example("category_i_year_end.jsonl")
        commands[8]["tonnes"] = "38"
        commands[14]["request_deferral"] = True
        commands[16]["tonnes"] = "2"
        commands[19]["command"] = "FULFIL_DEFERRED_RECYCLING"
        results = run(commands[:15] + commands[16:])
        self.assertFalse(any("error" in item for item in results), results)
        self.assertTrue(results[14]["deferred"])
        self.assertEqual(results[14]["rc_shortfall"], "0.000")
        self.assertEqual(results[18]["deferred_fulfilled_tonnes"], "2.000")
        self.assertEqual(results[19]["recycling_applied"], "0.000")

    def test_category_iii_deferred_recycling_fulfilment(self):
        commands = example()
        for command in commands:
            if command.get("category") == "II":
                command["category"] = "III"
            if command["command"] == "ALLOCATE_CATEGORY_II":
                command["command"] = "ALLOCATE_CATEGORY_III"
        results = run(commands)
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[14]["deferred_fulfilled_tonnes"], "2.000")
        self.assertEqual(results[15]["total_applied"], "0.000")

    def test_category_iii_deferred_shortfall_can_use_eol_within_old_cap(self):
        commands = example()
        for command in commands:
            if command.get("category") == "II":
                command["category"] = "III"
            if command["command"] == "ALLOCATE_CATEGORY_II":
                command["command"] = "ALLOCATE_CATEGORY_III"
        commands[11]["type"] = "EOL"
        results = run(commands)
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[14]["deferred_applications"][0]["certificate_type"], "EOL")
        self.assertEqual(results[14]["remaining_shortfall"], "0")
        self.assertIsNone(results[14]["refund_due_unrounded"])
        self.assertEqual(results[15]["total_applied"], "0.000")

    def test_fulfilment_on_old_year_end_is_rejected_without_changing_report(self):
        commands = example()
        fulfil = dict(commands[14], on_date="2027-03-31")
        results = run(commands[:11] + [fulfil, commands[-1]])
        self.assertIn("after the shortfall FY ends", results[11]["error"])
        self.assertEqual(results[-1]["remaining_shortfall"], "2.000")
        self.assertEqual(results[-1]["deferred_applications"], [])


if __name__ == "__main__":
    unittest.main()

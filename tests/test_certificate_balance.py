"""Check that certificate balances remain traceable as they are used."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def read_example(name):
    return (ROOT / "examples" / name).read_text(encoding="utf-8").splitlines()


class CertificateBalanceTests(unittest.TestCase):
    def test_capacity_allocation_and_expiry_are_reported_separately(self):
        results = run_commands(read_example("certificate_balance.jsonl"))
        self.assertFalse(any("error" in result for result in results), results)
        before, after, expired = results[7], results[9], results[10]
        self.assertEqual(before["valid_tonnes"], "40.000")
        self.assertEqual(before["invalid_tonnes"], "5.000")
        self.assertEqual(before["applied_tonnes"], "0.000")
        self.assertEqual(before["unused_valid_tonnes"], "40.000")
        self.assertEqual(after["applied_tonnes"], "30.000")
        self.assertEqual(after["unused_valid_tonnes"], "10.000")
        self.assertTrue(after["date_and_capacity_valid"])
        self.assertEqual(expired["unused_valid_tonnes"], "10.000")
        self.assertFalse(expired["date_and_capacity_valid"])
        self.assertEqual(expired["status"], "EXPIRED")
        self.assertEqual(expired["applied_tonnes"], "30.000")

    def test_backfill_updates_same_certificate_balance(self):
        commands = read_example("recycling_backfill.jsonl")
        check = json.dumps({"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C2",
                            "on_date": "2027-04-04"})
        results = run_commands(commands[:15] + [check, commands[15], check])
        self.assertFalse(any("error" in result for result in results), results)
        self.assertEqual(results[15]["unused_valid_tonnes"], "10.000")
        self.assertEqual(results[17]["applied_tonnes"], "10.000")
        self.assertEqual(results[17]["unused_valid_tonnes"], "0.000")

    def _split_certificate_commands(self, capacity):
        # Existing example closes FY 2026 with a paid 10 t shortfall.
        commands = [json.loads(line) for line in read_example("recycling_backfill.jsonl")]
        for cmd in commands:
            if cmd["command"] == "REGISTER_PROCESSOR":
                cmd["annual_capacity"] = capacity
            if cmd.get("id") == "C2":
                cmd["tonnes"] = "75"
        backfill, current = commands[-3:-1]
        return commands[:-3], backfill, current

    def test_split_balance_survives_backfill_current_use_carry_and_expiry(self):
        commands, backfill, current = self._split_certificate_commands("70")
        status = {"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C2",
                  "on_date": "2027-04-04"}
        quantity = {"command": "RECORD_QUANTITY", "pibo_id": "P1", "category": "II",
                    "fy_start_year": 2027, "tonnes": "100"}
        carry = dict(current, fy_start_year=2028, fy_number=4, on_date="2028-04-01")
        expired = dict(status, on_date="2029-04-01")
        commands.extend([backfill, status, current, status, quantity, carry, carry, expired])
        results = run_commands([json.dumps(cmd) for cmd in commands])
        self.assertFalse(any("error" in row for row in results), results)
        after_old, after_current = results[-7], results[-5]
        self.assertEqual(after_old["invalid_tonnes"], "5.000")
        self.assertEqual(after_old["unused_valid_tonnes"], "60.000")
        self.assertEqual(after_current["unused_valid_tonnes"], "10.000")
        self.assertEqual(results[-3]["carry_forward_applied"], "6.000")
        self.assertEqual(results[-2]["newly_applied"], [])
        self.assertEqual(results[-1]["applied_tonnes"], "66.000")
        self.assertEqual(results[-1]["unused_valid_tonnes"], "4.000")
        self.assertFalse(results[-1]["date_and_capacity_valid"])

    def test_current_use_then_failed_backfill_preserves_remaining_valid_balance(self):
        commands, backfill, current = self._split_certificate_commands("55")
        status = {"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C2",
                  "on_date": "2027-04-04"}
        commands.extend([current, status, backfill, status])
        results = run_commands([json.dumps(cmd) for cmd in commands])
        self.assertEqual([row for row in results if "error" in row], [results[-2]])
        self.assertIn("Insufficient eligible", results[-2]["error"])
        self.assertEqual(results[-3]["unused_valid_tonnes"], "5.000")
        self.assertEqual(results[-1]["unused_valid_tonnes"], "5.000")
        self.assertEqual(results[-1]["invalid_tonnes"], "20.000")

    def test_unknown_certificate_and_backdated_status_are_rejected(self):
        commands = read_example("certificate_balance.jsonl")[:10]
        commands += [json.dumps({"command": "GET_CERTIFICATE_STATUS", "certificate_id": "UNKNOWN",
                                 "on_date": "2026-05-04"}),
                     json.dumps({"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C1",
                                 "on_date": "2026-05-03"})]
        results = run_commands(commands)
        self.assertIn("not registered", results[-2]["error"])
        self.assertIn("date order", results[-1]["error"])


if __name__ == "__main__":
    unittest.main()

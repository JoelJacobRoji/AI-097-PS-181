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

    def test_backfill_updates_same_certificate_balance(self):
        commands = read_example("recycling_backfill.jsonl")
        check = json.dumps({"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C2",
                            "on_date": "2027-04-04"})
        results = run_commands(commands[:15] + [check, commands[15], check])
        self.assertFalse(any("error" in result for result in results), results)
        self.assertEqual(results[15]["unused_valid_tonnes"], "10.000")
        self.assertEqual(results[17]["applied_tonnes"], "10.000")
        self.assertEqual(results[17]["unused_valid_tonnes"], "0.000")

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

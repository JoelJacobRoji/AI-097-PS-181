"""Exercise important assignment boundaries across command flows."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


class RequiredEdgesIntegrationTests(unittest.TestCase):
    def test_31_march_certificate_applies_next_fy_but_expired_certificate_cannot_trade(self):
        commands = [
            {"command": "REGISTER_PIBO", "id": "P1", "name": "Example", "type": "Producer"},
            {"command": "RECORD_QUANTITY", "pibo_id": "P1", "fy_start_year": 2024, "category": "II", "tonnes": "100"},
            {"command": "RECORD_QUANTITY", "pibo_id": "P1", "fy_start_year": 2025, "category": "II", "tonnes": "100"},
            {"command": "REGISTER_PROCESSOR", "id": "R1", "name": "Example", "annual_capacity": "100"},
        ]
        for cert_id in ("APPLY", "TRADE"):
            commands.append({"command": "ISSUE_CERTIFICATE", "id": cert_id, "processor_id": "R1",
                             "category": "II", "tonnes": "10", "type": "RECYCLING", "rc_flag": False,
                             "generation_date": "2026-03-31"})
            commands.append({"command": "LIST_CERTIFICATE", "certificate_id": cert_id, "on_date": "2026-03-31"})
        commands += [
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "APPLY", "buyer_id": "P1",
             "on_date": "2026-03-31", "trade_value": "10000"},
            {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P1", "fy_start_year": 2026,
             "fy_number": 1, "on_date": "2026-04-01"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "TRADE", "buyer_id": "P1",
             "on_date": "2027-04-01", "trade_value": "10000"},
            {"command": "GET_CERTIFICATE_STATUS", "certificate_id": "TRADE", "on_date": "2027-04-01"},
        ]
        results = run(commands)
        self.assertFalse(any("error" in item for item in results[:10]), results)
        self.assertEqual(results[4]["expiry_date"], "2027-04-01")
        self.assertEqual(results[9]["newly_applied"], [{"certificate_id": "APPLY", "tonnes": "3.000"}])
        self.assertIn("unexpired", results[10]["error"])
        self.assertEqual(results[11]["status"], "EXPIRED")
        self.assertIsNone(results[11]["owner_id"])

    def test_partially_applied_certificate_cannot_be_transferred_again(self):
        path = ROOT / "examples" / "certificate_balance.jsonl"
        commands = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()[:10]]
        commands += [
            {"command": "REGISTER_PIBO", "id": "P2", "name": "Other", "type": "Producer"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "C1", "buyer_id": "P2",
             "on_date": "2026-05-05", "trade_value": "10000"},
            {"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C1", "on_date": "2026-05-05"},
        ]
        results = run(commands)
        self.assertEqual(results[9]["applied_tonnes"], "30.000")
        self.assertEqual(results[9]["unused_valid_tonnes"], "10.000")
        self.assertIn("error", results[11])
        self.assertEqual(results[12]["owner_id"], "P1")
        self.assertEqual(results[12]["applied_tonnes"], "30.000")
        self.assertEqual(results[12]["unused_valid_tonnes"], "10.000")

    def test_identical_command_files_produce_identical_results(self):
        for name in ("multicategory_compliance.jsonl", "partial_backfill.jsonl",
                     "carry_forward_reconciliation.jsonl"):
            with self.subTest(name=name):
                lines = (ROOT / "examples" / name).read_text(encoding="utf-8").splitlines()
                first = run_commands(lines)
                self.assertFalse(any("error" in item for item in first), first)
                self.assertEqual(first, run_commands(lines))


if __name__ == "__main__":
    unittest.main()

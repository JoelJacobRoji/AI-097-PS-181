"""Trace the supported capacity, validity and trade operations."""

import json
import unittest
from datetime import date
from pathlib import Path

from src.certificates.processor import Processor
from src.certificates.trading import transfer_certificate
from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


class CertificateRuleTraceTests(unittest.TestCase):
    def test_capacity_split_and_successful_trade_trace(self):
        lines = (ROOT / "examples" / "certificate_balance.jsonl").read_text(encoding="utf-8").splitlines()
        results = run_commands(lines)
        self.assertFalse(any("error" in item for item in results), results)
        trace = results[7]["rule_evaluations"]
        self.assertEqual([entry["rule_id"] for entry in trace], ["BR-06", "BR-05", "BR-05", "BR-12"])
        self.assertEqual(trace[0]["outcome"], "PARTIAL_CAPACITY")
        self.assertEqual((trace[0]["valid_tonnes"], trace[0]["invalid_tonnes"]), ("40.000", "5.000"))
        self.assertEqual((trace[-1]["buyer_id"], trace[-1]["platform_fee"], trace[-1]["gst"]),
                         ("P1", "200.000", "36.00000"))
        self.assertEqual(results[9]["rule_evaluations"], trace)
        self.assertEqual(results[7]["rule_ids_status"], "PARTIAL")

    def test_exhausted_capacity_is_recorded(self):
        processor = Processor("R", "Example", "0")
        cert = processor.issue("C", "II", "3", "RECYCLING", False, date(2026, 5, 1))
        self.assertEqual(cert.rule_evaluations[0]["outcome"], "NO_CAPACITY")
        self.assertEqual(cert.rule_evaluations[0]["invalid_tonnes"], "3.000")

    def test_second_transfer_does_not_add_completed_trade(self):
        processor = Processor("R", "Example", "10")
        cert = processor.issue("C", "II", "10", "RECYCLING", False, date(2026, 5, 1))
        cert.list_for_trade(date(2026, 5, 1))
        transfer_certificate(cert, "P1", date(2026, 5, 1), "100")
        with self.assertRaises(ValueError):
            transfer_certificate(cert, "P2", date(2026, 5, 2), "100")
        trades = [entry for entry in cert.rule_evaluations if entry["rule_id"] == "BR-12"]
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0]["buyer_id"], "P1")

    def test_failed_transfer_records_expiry_transition_once(self):
        commands = [
            {"command": "REGISTER_PIBO", "id": "P1", "name": "Example", "type": "Producer"},
            {"command": "REGISTER_PROCESSOR", "id": "R", "name": "Example", "annual_capacity": "10"},
            {"command": "ISSUE_CERTIFICATE", "id": "C", "processor_id": "R", "category": "II",
             "tonnes": "10", "type": "RECYCLING", "rc_flag": False, "generation_date": "2026-05-01"},
            {"command": "LIST_CERTIFICATE", "certificate_id": "C", "on_date": "2026-05-02"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "C", "buyer_id": "P1",
             "on_date": "2028-04-01", "trade_value": "100"},
            {"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C", "on_date": "2028-04-01"},
            {"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C", "on_date": "2028-04-01"},
        ]
        results = run(commands)
        self.assertIn("unexpired", results[4]["error"])
        trace = results[5]["rule_evaluations"]
        self.assertEqual(trace[-1]["event"], "EXPIRY_TRANSITION")
        self.assertEqual(trace[-1]["rule_id"], "BR-05")
        self.assertNotIn("BR-12", [item["rule_id"] for item in trace])
        self.assertEqual(results[6]["rule_evaluations"], trace)

    def test_invalid_price_does_not_add_successful_transfer_events(self):
        lines = (ROOT / "examples" / "certificate_balance.jsonl").read_text(encoding="utf-8").splitlines()
        commands = [json.loads(line) for line in lines[:7]]
        commands[-1]["trade_value"] = "-1"
        commands.append({"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C1", "on_date": "2026-05-03"})
        results = run(commands)
        self.assertIn("non-negative", results[-2]["error"])
        self.assertEqual([item["rule_id"] for item in results[-1]["rule_evaluations"]], ["BR-06", "BR-05"])

    def test_status_results_are_snapshots(self):
        lines = (ROOT / "examples" / "certificate_balance.jsonl").read_text(encoding="utf-8").splitlines()
        commands = [json.loads(line) for line in lines[:8]]
        first = {"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C1", "on_date": "2026-05-01"}
        commands.insert(5, first)
        results = run(commands)
        self.assertEqual(len(results[5]["rule_evaluations"]), 1)
        self.assertEqual(len(results[-1]["rule_evaluations"]), 4)


if __name__ == "__main__":
    unittest.main()

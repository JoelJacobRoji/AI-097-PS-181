"""Regression tests for the shared certificate model and command flow."""

import json
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from certificate_management import ProcessorRegistry
from certificate_management.capacity import CapacityManager
from certificate_management.certificate import Certificate
from certificate_management.lifecycle import record_application, RuleError
from src.certificates.processor import Certificate as CommandCertificate, Processor
from src.certificates.trading import transfer_certificate
from src.main import run_commands
from src.rule_error import RuleError as CommandRuleError


ROOT = Path(__file__).resolve().parents[1]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


def example(name):
    return [json.loads(line) for line in
            (ROOT / "examples" / name).read_text(encoding="utf-8").splitlines()]


class IntegrationTests(unittest.TestCase):

    def test_shared_class_and_rule_error(self):
        self.assertIs(CommandCertificate, Certificate)
        self.assertIs(CommandRuleError, RuleError)
        processor = Processor("R1", "Recycler", "15")
        cert = processor.issue("C1", "II", "20", "RECYCLING", False, date(2026, 5, 1))
        self.assertIsInstance(cert, Certificate)
        self.assertEqual(cert.valid_tonnes, Decimal("15"))
        self.assertEqual(cert.invalid_tonnes, Decimal("5"))
        self.assertEqual(processor.used_capacity[2026], Decimal("15"))

    def test_registry_capacity_manager_uses_processor_ledger(self):
        registry = ProcessorRegistry()
        processor = registry.register_processor("R1", "Recycler", "15")
        manager = CapacityManager(registry)
        processor.issue("FIRST", "I", "10", "RECYCLING", False, date(2026, 5, 1))
        cert = manager.issue_certificate("SECOND", "R1", "II", "8",
                                         "RECYCLING", False, date(2026, 5, 2))
        self.assertEqual(cert.valid_tonnes, Decimal("5"))
        self.assertEqual(cert.invalid_tonnes, Decimal("3"))
        self.assertEqual(manager.get_used_capacity("R1", 2026), Decimal("15"))
        self.assertEqual(processor.used_capacity[2026], Decimal("15"))

    def test_registration_and_issuance_quantity_policy(self):
        registry = ProcessorRegistry()
        for amount in ("1.0001", "-1", "NaN", "Infinity", 1.5):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    registry.register_processor("R1", "Recycler", amount)
                rows = run([{"command": "REGISTER_PROCESSOR", "id": "R1",
                             "name": "Recycler", "annual_capacity": amount}])
                self.assertIn("error", rows[0])
        processor = registry.register_processor("R1", "Recycler", "0")
        self.assertEqual(processor.annual_capacity_tonnes, Decimal("0.000"))
        self.assertEqual(CapacityManager(registry).issue_certificate(
            "C", "R1", "II", "3", "RECYCLING", False, date(2026, 5, 1)
        ).invalid_tonnes, Decimal("3"))
        rows = run([
            {"command": "REGISTER_PROCESSOR", "id": "R1", "name": "Recycler", "annual_capacity": "0"},
            {"command": "ISSUE_CERTIFICATE", "id": "C", "processor_id": "R1",
             "category": "II", "tonnes": "3", "type": "RECYCLING",
             "rc_flag": False, "generation_date": "2026-05-01"},
        ])
        self.assertEqual(rows[1]["valid_tonnes"], "0.000")
        self.assertEqual(rows[1]["invalid_tonnes"], "3.000")

    def test_partial_expiry_15_10_5_and_no_reuse(self):
        commands = example("certificate_balance.jsonl")[:10]
        for command in commands:
            if command["command"] == "RECORD_QUANTITY":
                command["tonnes"] = "25"
            if command["command"] == "REGISTER_PROCESSOR":
                command["annual_capacity"] = "15"
            if command["command"] == "ISSUE_CERTIFICATE":
                command["tonnes"] = "15"
            if command["command"] == "ALLOCATE_CATEGORY_II":
                command["fy_number"] = 2
        commands += [
            {"command": "RECORD_QUANTITY", "pibo_id": "P1", "category": "II",
             "fy_start_year": 2026, "tonnes": "25"},
            {"command": "RECORD_QUANTITY", "pibo_id": "P1", "category": "II",
             "fy_start_year": 2027, "tonnes": "25"},
            {"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C1", "on_date": "2028-03-31"},
            {"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C1", "on_date": "2028-04-01"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "C1", "buyer_id": "P1",
             "on_date": "2028-04-01", "trade_value": "100"},
            {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P1", "fy_start_year": 2028,
             "fy_number": 4, "on_date": "2028-04-01"},
            {"command": "GET_CERTIFICATE_STATUS", "certificate_id": "C1", "on_date": "2028-04-01"},
        ]
        results = run(commands)
        self.assertFalse(any("error" in row for row in results[:-3]), results)
        before, expired, trade, allocation, final = results[-5:]
        self.assertEqual(before["status"], "APPLIED")
        self.assertTrue(before["date_and_capacity_valid"])
        self.assertEqual(expired["status"], "EXPIRED")
        self.assertFalse(expired["date_and_capacity_valid"])
        self.assertEqual(expired["applied_tonnes"], "10.000")
        self.assertEqual(expired["unused_valid_tonnes"], "5.000")
        self.assertEqual(trade["rule_id"], "BR-05")
        self.assertEqual(allocation["newly_applied"], [])
        self.assertEqual(final["applied_tonnes"], "10.000")
        self.assertEqual(sum(event["event"] == "EXPIRY_TRANSITION"
                             for event in final["rule_evaluations"]), 1)

    def test_fully_consumed_status_is_preserved_provisionally(self):
        processor = Processor("R1", "Recycler", "1")
        day = date(2026, 3, 31)
        cert = processor.issue("C1", "II", "1", "RECYCLING", False, day)
        cert.list_for_trade(day)
        transfer_certificate(cert, "P1", day, "100")
        record_application(cert, "1", day)
        self.assertEqual(cert.update_expiry(date(2027, 4, 1)), "APPLIED")
        self.assertFalse(cert.is_date_and_capacity_valid(date(2027, 4, 1)))
        self.assertEqual(cert.applied_tonnes, Decimal("1"))

    def test_applied_tonnes_block_trade_even_if_listed(self):
        day = date(2026, 5, 1)
        cert = Processor("R1", "Recycler", "15").issue(
            "C1", "II", "15", "RECYCLING", False, day)
        cert.list_for_trade(day)
        cert.applied_tonnes = Decimal("10")
        with self.assertRaises(RuleError) as caught:
            transfer_certificate(cert, "P1", day, "100")
        self.assertEqual(caught.exception.rule_id, "BR-12")
        self.assertIsNone(cert.owner_id)

    def test_command_identifier_compatibility(self):
        commands = example("certificate_balance.jsonl")
        for command in commands:
            for field in ("id", "processor_id", "certificate_id", "pibo_id", "buyer_id"):
                if field in command:
                    command[field] = " " + command[field] + " "
        results = run(commands)
        self.assertFalse(any("error" in row for row in results), results)
        self.assertEqual(results[9]["certificate_id"], " C1 ")
        self.assertEqual(results[9]["owner_id"], " P1 ")


if __name__ == "__main__":
    unittest.main()

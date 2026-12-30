import json
import subprocess
import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.certificates.processor import Processor
from src.main import run_commands


class ProcessorTests(unittest.TestCase):
    def setUp(self):
        self.processor = Processor("R1", "Example", "100")

    def issue(self, identifier, tonnes, generated):
        return self.processor.issue(identifier, "II", tonnes, "RECYCLING", False, generated)

    def test_splits_certificate_at_capacity(self):
        self.issue("C1", "75", date(2025, 6, 1))
        cert = self.issue("C2", "40", date(2026, 3, 31))
        self.assertEqual(cert.valid_tonnes, Decimal("25.000"))
        self.assertEqual(cert.invalid_tonnes, Decimal("15.000"))
        self.assertEqual(self.processor.used_capacity[2025], Decimal("100.000"))

    def test_new_financial_year_has_separate_capacity(self):
        self.issue("C1", "100", date(2026, 3, 31))
        cert = self.issue("C2", "100", date(2026, 4, 1))
        self.assertEqual(cert.valid_tonnes, Decimal("100.000"))
        self.assertEqual(cert.invalid_tonnes, Decimal("0.000"))

    def test_expiry_and_not_yet_generated(self):
        cert = self.issue("C1", "1", date(2026, 3, 31))
        self.assertEqual(cert.expiry_date(), date(2027, 4, 1))
        self.assertFalse(cert.is_date_and_capacity_valid(date(2026, 3, 30)))
        self.assertTrue(cert.is_date_and_capacity_valid(date(2027, 3, 31)))
        self.assertFalse(cert.is_date_and_capacity_valid(date(2027, 4, 1)))

    def test_fully_excess_certificate_has_no_valid_tonnes(self):
        self.issue("C1", "100", date(2025, 4, 1))
        cert = self.issue("C2", "1", date(2025, 4, 2))
        self.assertFalse(cert.is_date_and_capacity_valid(date(2025, 4, 2)))

    def test_out_of_order_issue_rejected_without_changing_capacity(self):
        self.issue("C1", "10", date(2025, 5, 1))
        with self.assertRaises(ValueError):
            self.issue("C2", "20", date(2025, 4, 30))
        self.assertEqual(self.processor.used_capacity[2025], Decimal("10.000"))

    def test_invalid_inputs_are_rejected(self):
        for amount in ("0", "-1", "NaN", "0.0001", 0.1):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                self.issue("C1", amount, date(2025, 4, 1))
        with self.assertRaises(ValueError):
            self.processor.issue("C1", "II", "10", "RECYCLING", "false", date(2025, 4, 1))

    def test_duplicate_certificate_id_does_not_consume_capacity(self):
        lines = [
            '{"command":"REGISTER_PROCESSOR","id":"R1","name":"Processor","annual_capacity":"100"}',
            '{"command":"ISSUE_CERTIFICATE","id":"C1","processor_id":"R1","category":"II","tonnes":"60","type":"RECYCLING","rc_flag":false,"generation_date":"2025-04-01"}',
            '{"command":"ISSUE_CERTIFICATE","id":"C1","processor_id":"R1","category":"II","tonnes":"30","type":"RECYCLING","rc_flag":false,"generation_date":"2025-04-02"}',
            '{"command":"ISSUE_CERTIFICATE","id":"C2","processor_id":"R1","category":"II","tonnes":"40","type":"RECYCLING","rc_flag":false,"generation_date":"2025-04-03"}',
        ]
        results = run_commands(lines)
        self.assertEqual(results[2]["error"], "Certificate ID is already registered")
        self.assertEqual(results[3]["valid_tonnes"], "40.000")

    def test_example_command_file(self):
        root = Path(__file__).resolve().parent.parent
        completed = subprocess.run([sys.executable, "-m", "src.main", "examples/processor_certificates.jsonl"],
                                   cwd=root, text=True, capture_output=True, check=True)
        results = [json.loads(line) for line in completed.stdout.splitlines()]
        self.assertEqual(results[2]["valid_tonnes"], "25.000")
        self.assertEqual(results[2]["invalid_tonnes"], "15.000")
        self.assertTrue(results[3]["date_and_capacity_valid"])
        self.assertFalse(results[4]["date_and_capacity_valid"])


if __name__ == "__main__":
    unittest.main()

"""Test arithmetic using caller-asserted composting quantities."""

import json
import unittest
from decimal import Decimal
from pathlib import Path

from src.compliance.pibo import Pibo
from src.compliance.shortfalls import calculate_composting_shortfall
from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


class CompostingShortfallTests(unittest.TestCase):
    def setUp(self):
        self.pibo = Pibo("P1", "Example", "Producer")
        self.pibo.record_quantity(2024, "IV", "10")
        self.pibo.record_quantity(2025, "IV", "20")

    def test_caller_asserted_quantity_is_subtracted_from_target(self):
        result = calculate_composting_shortfall(self.pibo, 2026, 1, "12")
        self.assertEqual(result["composting_target"], Decimal("15.000"))
        self.assertEqual(result["caller_verified_composting"], Decimal("12.000"))
        self.assertEqual(result["composting_shortfall"], Decimal("3.000"))
        self.assertEqual(result["verification_status"], "CALLER_ASSERTED_NOT_CHECKED")

    def test_zero_full_and_over_target(self):
        self.assertEqual(calculate_composting_shortfall(self.pibo, 2026, 1, "0")["composting_shortfall"], Decimal("15.000"))
        self.assertEqual(calculate_composting_shortfall(self.pibo, 2026, 1, "15")["composting_shortfall"], Decimal("0.000"))
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            calculate_composting_shortfall(self.pibo, 2026, 1, "15.001")

    def test_invalid_quantities_and_missing_history_are_rejected(self):
        for value in ("-1", "NaN", "Infinity", "abc", "0.0001", None, 0.1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                calculate_composting_shortfall(self.pibo, 2026, 1, value)
        with self.assertRaisesRegex(ValueError, "No earlier"):
            calculate_composting_shortfall(Pibo("P2", "Other", "Producer"), 2026, 1, "0")

    def test_provisional_command_example(self):
        lines = (ROOT / "examples" / "composting_shortfall.jsonl").read_text(encoding="utf-8").splitlines()
        results = run_commands(lines)
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[-1]["composting_shortfall"], "3.000")
        self.assertEqual(results[-1]["verification_status"], "CALLER_ASSERTED_NOT_CHECKED")
        json.dumps(results[-1])


if __name__ == "__main__":
    unittest.main()

import json
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path

from src.compliance.pibo import Pibo
from src.compliance.shortfalls import calculate_recycling_shortfall


class RecyclingShortfallTests(unittest.TestCase):
    def setUp(self):
        self.pibo = Pibo("P1", "Example PIBO", "Producer")
        self.pibo.record_quantity(2024, "II", "100")
        self.pibo.record_quantity(2025, "II", "100")

    def test_partial_fulfilment(self):
        result = calculate_recycling_shortfall(self.pibo, 2026, 2, "II", "30")
        self.assertEqual(result["recycling_target"], Decimal("40.000"))
        self.assertEqual(result["applied_recycling"], Decimal("30.000"))
        self.assertEqual(result["recycling_shortfall"], Decimal("10.000"))

    def test_no_application_and_full_fulfilment(self):
        self.assertEqual(calculate_recycling_shortfall(self.pibo, 2026, 2, "II", "0")["recycling_shortfall"], Decimal("40.000"))
        self.assertEqual(calculate_recycling_shortfall(self.pibo, 2026, 2, "II", "40")["recycling_shortfall"], Decimal("0.000"))

    def test_rejects_over_application(self):
        with self.assertRaises(ValueError):
            calculate_recycling_shortfall(self.pibo, 2026, 2, "II", "40.001")

    def test_rejects_invalid_tonnes_and_category(self):
        for quantity in ("-1", "NaN", "Infinity", "abc", "0.0001", None, 0.1):
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                calculate_recycling_shortfall(self.pibo, 2026, 2, "II", quantity)
        with self.assertRaises(ValueError):
            calculate_recycling_shortfall(self.pibo, 2026, 2, "IV", "0")

    def test_command_file_end_to_end(self):
        root = Path(__file__).resolve().parent.parent
        completed = subprocess.run([sys.executable, "-m", "src.main", "examples/recycling_shortfall.jsonl"],
                                   cwd=root, text=True, capture_output=True, check=True)
        result = json.loads(completed.stdout.splitlines()[-1])
        self.assertEqual(result["recycling_target"], "40.000")
        self.assertEqual(result["applied_recycling"], "30.000")
        self.assertEqual(result["recycling_shortfall"], "10.000")


if __name__ == "__main__":
    unittest.main()

import json
import subprocess
import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.certificates.processor import Processor
from src.certificates.trading import transfer_certificate
from src.main import run_commands


class TradingTests(unittest.TestCase):
    def setUp(self):
        self.processor = Processor("R1", "Processor", "100")
        self.cert = self.processor.issue("C1", "II", "20", "RECYCLING", False, date(2026, 5, 1))

    def test_list_and_transfer_once_with_buyer_fees(self):
        self.cert.list_for_trade(date(2026, 5, 2))
        fees = transfer_certificate(self.cert, "P1", date(2026, 5, 3), "20000")
        self.assertEqual(fees["platform_fee"], Decimal("100"))
        self.assertEqual(fees["gst"], Decimal("18"))
        self.assertEqual(fees["total_fee"], Decimal("118"))
        self.assertEqual(self.cert.status, "TRANSFERRED")
        self.assertEqual(self.cert.owner_id, "P1")
        with self.assertRaises(ValueError):
            transfer_certificate(self.cert, "P2", date(2026, 5, 4), "20000")

    def test_transfer_requires_listing(self):
        with self.assertRaises(ValueError):
            transfer_certificate(self.cert, "P1", date(2026, 5, 2), "1000")
        self.assertEqual(self.cert.status, "ISSUED")

    def test_expiry_blocks_trade(self):
        self.cert.list_for_trade(date(2026, 5, 2))
        with self.assertRaises(ValueError):
            transfer_certificate(self.cert, "P1", date(2028, 4, 1), "1000")
        self.assertEqual(self.cert.status, "EXPIRED")

    def test_trade_on_last_valid_day(self):
        self.cert.list_for_trade(date(2026, 5, 2))
        transfer_certificate(self.cert, "P1", date(2028, 3, 31), "1000")
        self.assertEqual(self.cert.owner_id, "P1")

    def test_fractional_valid_lot_rejected_for_now(self):
        cert = self.processor.issue("C2", "II", "1.500", "RECYCLING", False, date(2026, 5, 1))
        cert.list_for_trade(date(2026, 5, 1))
        with self.assertRaises(ValueError):
            transfer_certificate(cert, "P1", date(2026, 5, 1), "100")
        self.assertEqual(cert.status, "LISTED")

    def test_event_dates_must_not_move_backwards(self):
        self.cert.list_for_trade(date(2026, 5, 5))
        with self.assertRaises(ValueError):
            transfer_certificate(self.cert, "P1", date(2026, 5, 4), "100")
        self.assertEqual(self.cert.status, "LISTED")

    def test_invalid_price_does_not_transfer(self):
        self.cert.list_for_trade(date(2026, 5, 2))
        for value in ("-1", "NaN", "abc", 0.1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                transfer_certificate(self.cert, "P1", date(2026, 5, 3), value)
        self.assertEqual(self.cert.status, "LISTED")

    def test_unknown_buyer_does_not_transfer(self):
        root = Path(__file__).resolve().parent.parent
        lines = (root / "examples/certificate_trade.jsonl").read_text(encoding="utf-8").splitlines()
        invalid = json.loads(lines[4])
        invalid["buyer_id"] = "UNKNOWN"
        results = run_commands(lines[:4] + [json.dumps(invalid), lines[5]])
        self.assertEqual(results[4]["error"], "Buyer PIBO is not registered")
        self.assertEqual(results[5]["status"], "LISTED")

    def test_example_command_file(self):
        root = Path(__file__).resolve().parent.parent
        completed = subprocess.run([sys.executable, "-m", "src.main", "examples/certificate_trade.jsonl"],
                                   cwd=root, text=True, capture_output=True, check=True)
        results = [json.loads(line) for line in completed.stdout.splitlines()]
        self.assertEqual(results[3]["status"], "LISTED")
        self.assertEqual(results[4]["status"], "TRANSFERRED")
        self.assertEqual(results[4]["owner_id"], "P1")
        self.assertEqual(Decimal(results[4]["total_fee"]), Decimal("118"))


if __name__ == "__main__":
    unittest.main()

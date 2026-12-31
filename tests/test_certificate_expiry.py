
import unittest
from datetime import date
from decimal import Decimal

from src.certificates.processor import Processor
from src.certificates.trading import transfer_certificate
from src.rule_error import RuleError


class CertificateExpiryTests(unittest.TestCase):

    def setUp(self):
        processor = Processor("R1", "Example", "10")
        self.cert = processor.issue(
            "C1", "II", "10", "RECYCLING", False,
            date(2026, 3, 31)
        )

        self.cert.list_for_trade(date(2026, 3, 31))

        transfer_certificate(
            self.cert, "P1", date(2026, 3, 31), "1000"
        )

        # Simulate the state written by a successful partial allocation.
        self.cert.status = "APPLIED"
        self.cert.applied_tonnes = Decimal("3.000")
        self.cert.last_event_date = date(2026, 4, 1)

    def test_partial_certificate_expires_at_fy_boundary(self):
        self.assertEqual(
            self.cert.expiry_date(), date(2027, 4, 1)
        )

        self.assertEqual(
            self.cert.update_expiry(date(2027, 3, 31)), "APPLIED"
        )

        self.assertEqual(
            self.cert.update_expiry(date(2027, 4, 1)), "EXPIRED"
        )

        self.assertFalse(
            self.cert.is_date_and_capacity_valid(date(2027, 4, 1))
        )

        self.assertEqual(self.cert.applied_tonnes, Decimal("3.000"))
        self.assertEqual(self.cert.valid_tonnes, Decimal("10.000"))
        self.assertEqual(self.cert.invalid_tonnes, Decimal("0.000"))
        self.assertEqual(self.cert.owner_id, "P1")
        self.assertTrue(self.cert.transferred_once)

    def test_expiry_is_recorded_once_and_cannot_be_reversed(self):
        expiry = date(2027, 4, 1)

        self.cert.update_expiry(expiry)
        self.cert.update_expiry(expiry)

        events = [
            event for event in self.cert.rule_evaluations
            if event["event"] == "EXPIRY_TRANSITION"
        ]

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["rule_id"], "BR-05")

        with self.assertRaises(RuleError) as caught:
            self.cert.update_expiry(date(2027, 3, 31))

        self.assertEqual(caught.exception.rule_id, "BR-05")
        self.assertEqual(self.cert.status, "EXPIRED")


if __name__ == "__main__":
    unittest.main()

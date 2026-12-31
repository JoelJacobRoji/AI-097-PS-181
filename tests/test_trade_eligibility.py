
import unittest
from datetime import date
from decimal import Decimal

from src.certificates.processor import Processor
from src.certificates.trading import transfer_certificate
from src.rule_error import RuleError


class TradeEligibilityTests(unittest.TestCase):

    def setUp(self):
        self.processor = Processor("R1", "Example", "100")
        self.on_date = date(2026, 5, 2)

    def listed_certificate(self, tonnes="20"):
        cert = self.processor.issue(
            "C1", "II", tonnes, "RECYCLING", False,
            date(2026, 5, 1)
        )
        cert.list_for_trade(self.on_date)
        return cert

    def test_applied_quantity_blocks_transfer_even_if_listed(self):
        # Direct domain test: guard against an inconsistent status.
        for amount in ("0.001", "20.000"):
            with self.subTest(applied=amount):
                self.processor = Processor("R1", "Example", "100")
                cert = self.listed_certificate()
                cert.applied_tonnes = Decimal(amount)

                before = dict(vars(cert))
                before["rule_evaluations"] = list(cert.rule_evaluations)

                with self.assertRaises(RuleError) as caught:
                    transfer_certificate(
                        cert, "P1", self.on_date, "1000"
                    )

                self.assertEqual(caught.exception.rule_id, "BR-12")
                self.assertEqual(vars(cert), before)

    def test_exactly_one_unapplied_tonne_can_be_traded(self):
        cert = self.listed_certificate("1.000")

        fees = transfer_certificate(
            cert, "P1", self.on_date, "1000"
        )

        self.assertEqual(cert.owner_id, "P1")
        self.assertEqual(cert.status, "TRANSFERRED")
        self.assertTrue(cert.transferred_once)
        self.assertEqual(cert.applied_tonnes, Decimal("0.000"))
        self.assertEqual(fees["platform_fee"], Decimal("5"))
        self.assertEqual(fees["gst"], Decimal("0.90"))
        self.assertEqual(fees["total_fee"], Decimal("5.90"))

    def test_below_one_tonne_is_rejected(self):
        cert = self.listed_certificate("0.999")

        with self.assertRaises(RuleError) as caught:
            transfer_certificate(
                cert, "P1", self.on_date, "1000"
            )

        self.assertEqual(caught.exception.rule_id, "BR-12")
        self.assertEqual(cert.status, "LISTED")
        self.assertIsNone(cert.owner_id)
        self.assertFalse(cert.transferred_once)


if __name__ == "__main__":
    unittest.main()

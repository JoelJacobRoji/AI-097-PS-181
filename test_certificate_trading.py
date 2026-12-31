import unittest
from datetime import date
from decimal import Decimal, localcontext

from certificate_management.certificate import Certificate
from certificate_management.processor import ProcessorRegistry
from certificate_management.capacity import CapacityManager
from certificate_management.lifecycle import (
    RuleError, list_certificate, record_application
)
from certificate_management.trading import (
    calculate_trade_fees, transfer_certificate
)


class TradingTests(unittest.TestCase):

    def setUp(self):
        self.day = date(2026, 3, 31)

    def make_certificate(self, tonnes="10", listed=True):
        cert = Certificate(
            "C1", "R1", "II", "RECYCLING", False,
            self.day, tonnes, "0"
        )

        if listed:
            list_certificate(cert, self.day)

        return cert

    def test_fee_calculation(self):
        self.assertEqual(calculate_trade_fees("10000"), {
            "platform_fee": Decimal("50"),
            "gst": Decimal("9"),
            "total_fee": Decimal("59")
        })

    def test_exact_unrounded_fee(self):
        with localcontext() as context:
            context.prec = 4

            self.assertEqual(calculate_trade_fees("123.45"), {
                "platform_fee": Decimal("0.61725"),
                "gst": Decimal("0.111105"),
                "total_fee": Decimal("0.728355")
            })

    def test_successful_one_tonne_trade(self):
        cert = self.make_certificate("1")

        fees = transfer_certificate(
            cert, "P1", self.day, "10000"
        )

        self.assertEqual(fees["total_fee"], Decimal("59"))
        self.assertEqual(cert.status, "TRANSFERRED")
        self.assertEqual(cert.owner_id, "P1")
        self.assertTrue(cert.transferred_once)
        self.assertEqual(cert.valid_tonnes, Decimal("1"))
        self.assertEqual(
            cert.rule_evaluations[-1]["rule_id"], "BR-12"
        )

    def test_trade_below_minimum_or_fractional_lot(self):
        for quantity in ("0.999", "1.500"):
            with self.subTest(quantity=quantity):
                cert = self.make_certificate(quantity)

                with self.assertRaises(RuleError):
                    transfer_certificate(
                        cert, "P1", self.day, "10000"
                    )

                self.assertEqual(cert.status, "LISTED")
                self.assertIsNone(cert.owner_id)

    def test_unlisted_certificate_rejected(self):
        cert = self.make_certificate(listed=False)

        with self.assertRaises(RuleError):
            transfer_certificate(cert, "P1", self.day, "10000")

        self.assertEqual(cert.status, "ISSUED")

    def test_second_trade_rejected(self):
        cert = self.make_certificate()

        transfer_certificate(cert, "P1", self.day, "10000")

        with self.assertRaises(RuleError):
            transfer_certificate(cert, "P2", self.day, "10000")

        self.assertEqual(cert.owner_id, "P1")

    def test_applied_certificate_rejected(self):
        cert = self.make_certificate()

        transfer_certificate(cert, "P1", self.day, "10000")
        record_application(cert, "3", self.day)

        with self.assertRaises(RuleError):
            transfer_certificate(cert, "P2", self.day, "10000")

        self.assertEqual(cert.applied_tonnes, Decimal("3"))
        self.assertEqual(cert.owner_id, "P1")

    def test_expiry_boundary(self):
        cert = self.make_certificate()

        transfer_certificate(
            cert, "P1", date(2027, 3, 31), "10000"
        )

        self.assertEqual(cert.status, "TRANSFERRED")

        cert = self.make_certificate()

        with self.assertRaises(RuleError) as caught:
            transfer_certificate(
                cert, "P1", date(2027, 4, 1), "10000"
            )

        self.assertEqual(caught.exception.rule_id, "BR-05")
        self.assertEqual(cert.status, "EXPIRED")
        self.assertIsNone(cert.owner_id)

    def test_invalid_trade_value_does_not_transfer(self):
        for value in (
            "-1", "NaN", "Infinity", "abc",
            None, 1.5, "1e-1000100"
        ):
            with self.subTest(value=value):
                cert = self.make_certificate()
                trace_before = list(cert.rule_evaluations)

                with self.assertRaises(ValueError):
                    transfer_certificate(
                        cert, "P1", self.day, value
                    )

                self.assertEqual(cert.status, "LISTED")
                self.assertIsNone(cert.owner_id)
                self.assertFalse(cert.transferred_once)
                self.assertEqual(cert.rule_evaluations, trace_before)

    def test_invalid_buyer_does_not_transfer(self):
        cert = self.make_certificate()

        with self.assertRaises(ValueError):
            transfer_certificate(cert, " ", self.day, "10000")

        self.assertEqual(cert.status, "LISTED")
        self.assertIsNone(cert.owner_id)

    def test_capacity_to_trade_to_application(self):
        registry = ProcessorRegistry()

        registry.register_processor("R1", "Recycler", "10")

        manager = CapacityManager(registry)

        cert = manager.issue_certificate(
            "C1", "R1", "II", "12",
            "RECYCLING", False, self.day
        )

        list_certificate(cert, self.day)
        transfer_certificate(cert, "P1", self.day, "10000")
        record_application(cert, "10", self.day)

        self.assertEqual(cert.status, "APPLIED")
        self.assertEqual(cert.invalid_tonnes, Decimal("2"))
        self.assertEqual(cert.applied_tonnes, Decimal("10"))

        self.assertEqual(
            manager.get_used_capacity("R1", 2025),
            Decimal("10")
        )

        self.assertIs(manager.get_certificate("C1"), cert)

    def test_revoked_certificate_rejected(self):
        cert = self.make_certificate()
        cert.status = "REVOKED"

        with self.assertRaises(RuleError):
            transfer_certificate(cert, "P1", self.day, "10000")

        self.assertEqual(cert.status, "REVOKED")
        self.assertIsNone(cert.owner_id)


if __name__ == "__main__":
    unittest.main()
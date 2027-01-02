
import unittest
from datetime import date
from decimal import Decimal

from certificate_management.certificate import Certificate
from certificate_management.lifecycle import (
    RuleError, update_expiry, list_certificate,
    record_transfer, record_application
)


class LifecycleTests(unittest.TestCase):

    def setUp(self):
        self.day = date(2026, 3, 31)

        self.cert = Certificate(
            "C1", "R1", "II", "RECYCLING", False,
            self.day, "10", "0"
        )

    def transfer(self):
        list_certificate(self.cert, self.day)
        record_transfer(self.cert, "P1", self.day)

    def test_legal_lifecycle(self):
        self.assertEqual(self.cert.status, "ISSUED")

        self.transfer()
        self.assertEqual(self.cert.status, "TRANSFERRED")

        record_application(self.cert, "3", date(2026, 4, 1))
        record_application(self.cert, "7", date(2026, 4, 2))

        self.assertEqual(self.cert.status, "APPLIED")
        self.assertEqual(self.cert.applied_tonnes, Decimal("10.000"))
        self.assertEqual(self.cert.owner_id, "P1")

    def test_illegal_transitions(self):
        with self.assertRaises(RuleError):
            record_transfer(self.cert, "P1", self.day)

        with self.assertRaises(RuleError):
            record_application(self.cert, "1", self.day)

        list_certificate(self.cert, self.day)

        with self.assertRaises(RuleError):
            list_certificate(self.cert, self.day)

        self.assertEqual(self.cert.status, "LISTED")

    def test_repeat_transfer_rejected(self):
        self.transfer()

        with self.assertRaises(RuleError) as caught:
            record_transfer(self.cert, "P2", self.day)

        self.assertEqual(caught.exception.rule_id, "BR-12")
        self.assertEqual(self.cert.owner_id, "P1")

    def test_partial_application_expires_with_history_preserved(self):
        self.transfer()

        record_application(self.cert, "3", date(2026, 4, 1))

        self.assertEqual(
            update_expiry(self.cert, date(2027, 3, 31)), "APPLIED"
        )

        self.assertEqual(
            update_expiry(self.cert, date(2027, 4, 1)), "EXPIRED"
        )

        self.assertEqual(
            update_expiry(self.cert, date(2027, 4, 1)), "EXPIRED"
        )

        self.assertEqual(
            sum(event["event"] == "EXPIRY_TRANSITION"
                for event in self.cert.rule_evaluations), 1
        )
        self.assertEqual(self.cert.applied_tonnes, Decimal("3.000"))
        self.assertEqual(self.cert.owner_id, "P1")

        with self.assertRaises(RuleError) as caught:
            record_application(self.cert, "1", date(2027, 4, 1))

        self.assertEqual(caught.exception.rule_id, "BR-05")

    def test_application_cannot_exceed_valid_balance(self):
        self.transfer()

        record_application(self.cert, "3", self.day)

        with self.assertRaises(RuleError):
            record_application(self.cert, "8", self.day)

        self.assertEqual(self.cert.applied_tonnes, Decimal("3.000"))

    def test_expired_certificate_cannot_be_traded(self):
        list_certificate(self.cert, self.day)

        with self.assertRaises(RuleError) as caught:
            record_transfer(self.cert, "P1", date(2027, 4, 1))

        self.assertEqual(caught.exception.rule_id, "BR-05")
        self.assertEqual(self.cert.status, "EXPIRED")
        self.assertIsNone(self.cert.owner_id)

    def test_revoked_state_cannot_be_reopened(self):
        # Model a revocation already approved by an external authority.
        self.cert.status = "REVOKED"

        for action, args in (
            (list_certificate, (self.cert, self.day)),
            (record_transfer, (self.cert, "P1", self.day)),
            (record_application, (self.cert, "1", self.day))
        ):
            with self.subTest(action=action.__name__), self.assertRaises(RuleError):
                action(*args)

        self.assertEqual(
            update_expiry(self.cert, date(2027, 4, 1)), "REVOKED"
        )

    def test_backdated_event_rejected(self):
        list_certificate(self.cert, date(2026, 4, 1))

        with self.assertRaises(RuleError):
            record_transfer(self.cert, "P1", self.day)

        self.assertEqual(self.cert.status, "LISTED")


if __name__ == "__main__":
    unittest.main()

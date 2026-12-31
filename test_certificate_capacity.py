
import unittest
from datetime import date
from decimal import Decimal

from certificate_management.processor import ProcessorRegistry
from certificate_management.capacity import CapacityManager


class CapacityTests(unittest.TestCase):

    def setUp(self):
        self.registry = ProcessorRegistry()

        self.registry.register_processor("R1", "Example", "100")
        self.registry.register_processor("R2", "Other", "100")

        self.manager = CapacityManager(self.registry)

    def issue(
        self, identifier, tonnes, generated,
        processor="R1", category="II"
    ):
        return self.manager.issue_certificate(
            identifier, processor, category, tonnes,
            "RECYCLING", False, generated
        )

    def test_certificate_straddles_capacity(self):
        self.issue("C1", "75.125", date(2026, 4, 1), category="I")

        cert = self.issue(
            "C2", "40", date(2026, 4, 2), category="III"
        )

        self.assertEqual(cert.valid_tonnes, Decimal("24.875"))
        self.assertEqual(cert.invalid_tonnes, Decimal("15.125"))

        self.assertEqual(
            self.manager.get_used_capacity("R1", 2026),
            Decimal("100.000")
        )

        self.assertIs(self.manager.get_certificate("C2"), cert)

    def test_fully_excess_certificate(self):
        self.issue("C1", "100", date(2026, 4, 1))
        cert = self.issue("C2", "10", date(2026, 4, 2))

        self.assertEqual(cert.valid_tonnes, Decimal("0.000"))
        self.assertEqual(cert.invalid_tonnes, Decimal("10.000"))

    def test_financial_year_and_processor_capacity_are_separate(self):
        self.issue("C1", "100", date(2026, 3, 31))

        next_year = self.issue("C2", "100", date(2026, 4, 1))

        other = self.issue(
            "C3", "100", date(2026, 4, 1), processor="R2"
        )

        self.assertEqual(next_year.valid_tonnes, Decimal("100.000"))
        self.assertEqual(other.valid_tonnes, Decimal("100.000"))

        self.assertEqual(
            self.manager.get_used_capacity("R1", 2025),
            Decimal("100.000")
        )

    def test_duplicate_rejected_across_processors_and_years(self):
        self.issue("C1", "60", date(2026, 3, 31))

        with self.assertRaises(ValueError):
            self.issue(
                "C1", "20", date(2026, 4, 1), processor="R2"
            )

        self.assertEqual(
            self.manager.get_used_capacity("R2", 2026),
            Decimal("0.000")
        )

    def test_unregistered_processor_does_not_reserve_id(self):
        with self.assertRaises(ValueError):
            self.issue(
                "C1", "10", date(2026, 4, 1), processor="UNKNOWN"
            )

        self.assertIsNone(self.manager.get_certificate("C1"))

        cert = self.issue("C1", "10", date(2026, 4, 1))

        self.assertEqual(cert.valid_tonnes, Decimal("10.000"))

    def test_invalid_quantity_or_category_does_not_consume_capacity(self):
        for tonnes, category in (
            ("0.0001", "II"), ("0", "II"), ("10", "V")
        ):
            with self.subTest(tonnes=tonnes, category=category):
                with self.assertRaises(ValueError):
                    self.issue(
                        "C1", tonnes, date(2026, 4, 1),
                        category=category
                    )

        self.assertIsNone(self.manager.get_certificate("C1"))

        self.assertEqual(
            self.manager.get_used_capacity("R1", 2026),
            Decimal("0.000")
        )

    def test_out_of_order_issuance_does_not_consume_capacity(self):
        self.issue("C1", "60", date(2026, 4, 2))

        with self.assertRaises(ValueError):
            self.issue("C2", "10", date(2026, 4, 1))

        cert = self.issue("C2", "40", date(2026, 4, 2))

        self.assertEqual(cert.valid_tonnes, Decimal("40.000"))


if __name__ == "__main__":
    unittest.main()

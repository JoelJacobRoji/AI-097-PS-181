
import unittest
from datetime import date
from decimal import Decimal

from certificate_management.certificate import Certificate, financial_year_start


class CertificateTests(unittest.TestCase):

    def make_certificate(self, **changes):
        fields = {
            "certificate_id": "C1",
            "processor_id": "R1",
            "category": "II",
            "certificate_type": "RECYCLING",
            "rc_flag": False,
            "generation_date": date(2026, 3, 31),
            "valid_tonnes": "10.125",
            "invalid_tonnes": "0.875"
        }

        fields.update(changes)
        return Certificate(**fields)

    def test_financial_year_boundary(self):
        self.assertEqual(
            financial_year_start(date(2026, 3, 31)), 2025
        )
        self.assertEqual(
            financial_year_start(date(2026, 4, 1)), 2026
        )

    def test_certificate_generated_on_31_march(self):
        cert = self.make_certificate()

        self.assertEqual(cert.expiry_date(), date(2027, 4, 1))

        self.assertFalse(
            cert.is_date_and_capacity_valid(date(2026, 3, 30))
        )
        self.assertTrue(
            cert.is_date_and_capacity_valid(date(2026, 3, 31))
        )
        self.assertTrue(
            cert.is_date_and_capacity_valid(date(2026, 4, 1))
        )
        self.assertTrue(
            cert.is_date_and_capacity_valid(date(2027, 3, 31))
        )
        self.assertFalse(
            cert.is_date_and_capacity_valid(date(2027, 4, 1))
        )

    def test_exact_quantity_storage(self):
        cert = self.make_certificate()

        self.assertEqual(cert.valid_tonnes, Decimal("10.125"))
        self.assertEqual(cert.invalid_tonnes, Decimal("0.875"))

    def test_fully_excess_certificate_cannot_be_used(self):
        cert = self.make_certificate(
            valid_tonnes="0", invalid_tonnes="10"
        )

        self.assertFalse(
            cert.is_date_and_capacity_valid(date(2026, 4, 1))
        )

    def test_invalid_certificate_fields(self):
        cases = [
            {"certificate_id": ""},
            {"processor_id": " "},
            {"category": "V"},
            {"certificate_type": "OTHER"},
            {"rc_flag": "false"},
            {"generation_date": "2026-03-31"},
            {"generation_date": date(9998, 4, 1)},
            {"valid_tonnes": "-1"},
            {"invalid_tonnes": "NaN"},
            {"valid_tonnes": "0.0001"},
            {"valid_tonnes": 0.1},
            {"valid_tonnes": "0", "invalid_tonnes": "0"}
        ]

        for changes in cases:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.make_certificate(**changes)

    def test_invalid_check_date(self):
        cert = self.make_certificate()

        with self.assertRaises(ValueError):
            cert.is_date_and_capacity_valid("2026-04-01")


if __name__ == "__main__":
    unittest.main()

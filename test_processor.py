
import unittest
from decimal import Decimal

from certificate_management import ProcessorRegistry


class TestProcessorRegistry(unittest.TestCase):

    def setUp(self):
        self.registry = ProcessorRegistry()

    def test_register_processor(self):
        processor = self.registry.register_processor(
            "P001", "Green Recycling Ltd", "100.500"
        )

        self.assertEqual(processor.processor_id, "P001")
        self.assertEqual(
            processor.annual_capacity_tonnes,
            Decimal("100.500")
        )

    def test_duplicate_registration(self):
        self.registry.register_processor(
            "P001", "Green Recycling Ltd", "100"
        )

        with self.assertRaises(ValueError):
            self.registry.register_processor(
                "P001", "Another Processor", "200"
            )

    def test_zero_capacity_allowed(self):
        processor = self.registry.register_processor(
            "P002", "Test Processor", "0"
        )
        self.assertEqual(processor.annual_capacity_tonnes, Decimal("0.000"))

    def test_negative_capacity_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register_processor(
                "P003", "Test Processor", "-50"
            )

    def test_processor_lookup(self):
        self.registry.register_processor(
            "P001", "Green Recycling Ltd", "100"
        )

        self.assertTrue(self.registry.is_registered("P001"))
        self.assertIsNone(self.registry.get_processor("P999"))


if __name__ == "__main__":
    unittest.main()

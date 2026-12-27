import json
import subprocess
import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.certificates.allocation import allocate_category_i, allocate_category_ii
from src.certificates.processor import Processor
from src.certificates.trading import transfer_certificate
from src.compliance.pibo import Pibo


class CategoryICarryForwardTests(unittest.TestCase):
    def setUp(self):
        self.pibo = Pibo("P1", "Example", "Producer")
        for year in (2024, 2025, 2026):
            self.pibo.record_quantity(year, "I", "100")
        for year in (2024, 2025):
            self.pibo.record_quantity(year, "II", "100")
        self.processor = Processor("R1", "Processor", "500")
        self.certificates = {}
        self.states = {}

    def certificate(self, identifier, category, tonnes, generated, rc=False):
        cert = self.processor.issue(identifier, category, tonnes, "RECYCLING", rc, generated)
        cert.list_for_trade(generated)
        transfer_certificate(cert, "P1", generated, "100")
        self.certificates[identifier] = cert
        return cert

    def test_rc_first_uses_shared_category_i_carry_cap(self):
        old = self.certificate("OLD", "I", "20", date(2025, 5, 1), rc=True)
        self.certificate("NEW", "I", "30", date(2026, 5, 1), rc=True)
        self.certificate("PLAIN", "I", "50", date(2026, 5, 1))
        result = allocate_category_i(self.pibo, self.certificates, 2026, 2, date(2026, 6, 1), self.states)
        self.assertEqual(result["carry_forward_limit"], "6.000")
        self.assertEqual(result["carry_forward_applied"], "6.000")
        self.assertEqual(result["rc_applied"], "30.000")
        self.assertEqual(result["recycling_applied"], "56.000")
        self.assertEqual(result["recycling_shortfall"], "4.000")
        self.assertEqual(old.applied_tonnes, Decimal("6.000"))
        again = allocate_category_i(self.pibo, self.certificates, 2026, 2, date(2026, 6, 2), self.states)
        self.assertEqual(again["carry_forward_applied"], "6.000")
        self.assertEqual(again["newly_applied"], [])

    def test_unmet_rc_does_not_spill_old_rc_tonnes(self):
        old = self.certificate("OLD", "I", "20", date(2025, 5, 1), rc=True)
        result = allocate_category_i(self.pibo, self.certificates, 2026, 2, date(2026, 6, 1), self.states)
        self.assertEqual(result["rc_shortfall"], "24.000")
        self.assertEqual(result["recycling_applied"], "0.000")
        self.assertEqual(old.applied_tonnes, Decimal("6.000"))

    def test_previous_year_category_i_can_count_for_category_ii_caps(self):
        cert = self.certificate("OLD-I", "I", "10", date(2025, 5, 1))
        result = allocate_category_ii(self.pibo, self.certificates, 2026, 2, date(2026, 6, 1), self.states)
        self.assertEqual(result["carry_forward_limit"], "4.000")
        self.assertEqual(result["carry_forward_applied"], "4.000")
        self.assertEqual(result["cross_category_applied"], "4.000")
        self.assertEqual(cert.applied_tonnes, Decimal("4.000"))

    def test_category_ii_and_substituted_old_certificate_share_carry_cap(self):
        self.certificate("OLD-II", "II", "2", date(2025, 5, 1))
        self.certificate("OLD-I", "I", "10", date(2025, 5, 1))
        result = allocate_category_ii(self.pibo, self.certificates, 2026, 2, date(2026, 6, 1), self.states)
        self.assertEqual(result["carry_forward_applied"], "4.000")
        self.assertEqual(result["cross_category_applied"], "2.000")
        self.assertEqual(result["recycling_shortfall"], "36.000")

    def test_old_rc_for_category_ii_waits_for_satisfied_rc(self):
        self.certificate("OLD-RC", "I", "10", date(2025, 5, 1), rc=True)
        result = allocate_category_ii(self.pibo, self.certificates, 2026, 2, date(2026, 6, 1), self.states)
        self.assertEqual(result["cross_category_applied"], "0.000")

    def test_example_command_file(self):
        root = Path(__file__).resolve().parent.parent
        completed = subprocess.run([sys.executable, "-m", "src.main", "examples/category_i_carry_forward.jsonl"],
                                   cwd=root, text=True, capture_output=True, check=True)
        result = json.loads(completed.stdout.splitlines()[-1])
        self.assertEqual(result["carry_forward_applied"], "6.000")
        self.assertEqual(result["rc_applied"], "30.000")
        self.assertEqual(result["recycling_shortfall"], "4.000")


if __name__ == "__main__":
    unittest.main()

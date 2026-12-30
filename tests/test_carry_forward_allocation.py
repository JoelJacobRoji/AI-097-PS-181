import json
import subprocess
import sys
import unittest
from copy import deepcopy
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.certificates.allocation import allocate_category_ii, allocate_category_iii
from src.certificates.processor import Processor
from src.certificates.trading import transfer_certificate
from src.compliance.environmental_compensation import calculate_environmental_compensation
from src.compliance.pibo import Pibo


class CarryForwardAllocationTests(unittest.TestCase):
    def setUp(self):
        self.pibo = Pibo("P1", "Example", "Producer")
        for year in (2023, 2024, 2025):
            self.pibo.record_quantity(year, "II", "100")
        for year in (2024, 2025):
            self.pibo.record_quantity(year, "III", "200")
        self.processor = Processor("R1", "Processor", "500")
        self.certificates = {}
        self.states = {}

    def certificate(self, identifier, category, amount, generated, kind="RECYCLING"):
        cert = self.processor.issue(identifier, category, amount, kind, False, generated)
        cert.list_for_trade(generated)
        transfer_certificate(cert, "P1", generated, "100")
        self.certificates[identifier] = cert
        return cert

    def test_expiring_eol_preserves_one_tonne_and_avoids_next_year_ec(self):
        pibo = Pibo("P1", "Example", "Producer")
        # FY2: 40% of 25 t. FY3: 50% of 20 t.
        for year, amount in [(2024, "25"), (2025, "25"), (2026, "15")]:
            pibo.record_quantity(year, "III", amount)
        self.certificate("OLD", "III", "1", date(2026, 3, 31), kind="EOL")
        self.certificate("MID", "III", "10", date(2026, 4, 1))
        self.certificate("NEW", "III", "9", date(2027, 4, 1))

        def next_ec(stock):
            states = {}
            first = allocate_category_iii(pibo, stock, 2026, 2, date(2026, 6, 1), states)
            self.assertEqual(first["recycling_shortfall"], "0.000")
            second = allocate_category_iii(pibo, stock, 2027, 3, date(2027, 6, 1), states)
            return calculate_environmental_compensation(second["recycling_shortfall"], "III", False, False)

        without_old = deepcopy(self.certificates)
        del without_old["OLD"]
        self.assertEqual(next_ec(self.certificates), Decimal("0"))
        self.assertEqual(next_ec(without_old), Decimal("10000"))

    def test_prior_year_first_and_capped_then_current_year(self):
        old = self.certificate("OLD", "II", "30", date(2025, 5, 1))
        self.certificate("NEW", "II", "50", date(2026, 5, 1))
        result = allocate_category_ii(self.pibo, self.certificates, 2026, 2, date(2026, 6, 1), self.states)
        self.assertEqual(result["newly_applied"], [
            {"certificate_id": "OLD", "tonnes": "4.000"},
            {"certificate_id": "NEW", "tonnes": "36.000"},
        ])
        self.assertEqual(result["carry_forward_limit"], "4.000")
        self.assertEqual(result["carry_forward_applied"], "4.000")
        self.assertEqual(old.valid_tonnes - old.applied_tonnes, Decimal("26.000"))

    def test_partly_used_previous_year_certificate_cannot_be_double_counted(self):
        cert = self.certificate("OLD", "II", "50", date(2025, 5, 1))
        earlier = allocate_category_ii(self.pibo, self.certificates, 2025, 1, date(2025, 6, 1), self.states)
        later = allocate_category_ii(self.pibo, self.certificates, 2026, 2, date(2026, 6, 1), self.states)
        self.assertEqual(earlier["total_applied"], "30.000")
        self.assertEqual(later["carry_forward_applied"], "4.000")
        self.assertEqual(cert.applied_tonnes, Decimal("34.000"))
        self.assertEqual(cert.valid_tonnes - cert.applied_tonnes, Decimal("16.000"))

    def test_carry_and_eol_caps_both_apply_to_category_iii(self):
        self.certificate("OLD-EOL", "III", "50", date(2025, 5, 1), kind="EOL")
        self.certificate("NEW-EOL", "III", "50", date(2026, 5, 1), kind="EOL")
        result = allocate_category_iii(self.pibo, self.certificates, 2026, 3, date(2026, 6, 1), self.states)
        self.assertEqual(result["carry_forward_limit"], "10.000")
        self.assertEqual(result["carry_forward_applied"], "10.000")
        self.assertEqual(result["eol_limit"], "40.000")
        self.assertEqual(result["eol_applied"], "40.000")
        self.assertEqual(result["recycling_shortfall"], "60.000")

    def test_cap_persists_across_repeated_commands(self):
        self.certificate("OLD", "II", "30", date(2025, 5, 1))
        first = allocate_category_ii(self.pibo, self.certificates, 2026, 2, date(2026, 6, 1), self.states)
        second = allocate_category_ii(self.pibo, self.certificates, 2026, 2, date(2026, 6, 2), self.states)
        self.assertEqual(first["carry_forward_applied"], "4.000")
        self.assertEqual(second["newly_applied"], [])
        self.assertEqual(second["carry_forward_applied"], "4.000")

    def test_expired_two_year_old_certificate_is_not_applied(self):
        self.certificate("EXPIRED", "II", "20", date(2025, 3, 31))
        result = allocate_category_ii(self.pibo, self.certificates, 2026, 2, date(2026, 4, 1), self.states)
        self.assertEqual(result["total_applied"], "0.000")

    def test_cross_category_is_conservatively_blocked_by_unused_category_ii(self):
        self.certificate("OLD-II", "II", "30", date(2025, 5, 1))
        self.certificate("NEW-I", "I", "20", date(2026, 5, 1))
        result = allocate_category_ii(self.pibo, self.certificates, 2026, 2, date(2026, 6, 1), self.states)
        self.assertEqual(result["carry_forward_applied"], "4.000")
        self.assertEqual(result["cross_category_applied"], "0.000")
        self.assertEqual(result["recycling_shortfall"], "36.000")

    def test_example_command_file(self):
        root = Path(__file__).resolve().parent.parent
        completed = subprocess.run([sys.executable, "-m", "src.main", "examples/carry_forward.jsonl"],
                                   cwd=root, text=True, capture_output=True, check=True)
        result = json.loads(completed.stdout.splitlines()[-1])
        self.assertEqual(result["carry_forward_applied"], "4.000")
        self.assertEqual(result["recycling_shortfall"], "0.000")


if __name__ == "__main__":
    unittest.main()

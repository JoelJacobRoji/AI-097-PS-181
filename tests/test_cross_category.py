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


class CrossCategoryTests(unittest.TestCase):
    def setUp(self):
        self.pibo = Pibo("P1", "Example", "Producer")
        self.pibo.record_quantity(2024, "II", "500")
        self.pibo.record_quantity(2025, "II", "500")
        self.processor = Processor("R1", "Processor", "1000")
        self.certificates = {}
        self.states = {}

    def certificate(self, identifier, category, tonnes, rc=False, owner="P1", kind="RECYCLING"):
        generated = date(2026, 4, 1)
        cert = self.processor.issue(identifier, category, tonnes, kind, rc, generated)
        cert.list_for_trade(generated)
        transfer_certificate(cert, owner, generated, "100")
        self.certificates[identifier] = cert
        return cert

    def allocate_ii(self, day=date(2026, 6, 1)):
        return allocate_category_ii(self.pibo, self.certificates, 2026, 2, day, self.states)

    def test_category_ii_first_then_category_i_up_to_ten_percent(self):
        self.certificate("C2", "II", "170")
        c1 = self.certificate("C1", "I", "35")
        result = self.allocate_ii()
        self.assertEqual(result["recycling_target"], "200.000")
        self.assertEqual(result["cross_category_limit"], "20.000")
        self.assertEqual(result["cross_category_applied"], "20.000")
        self.assertEqual(result["recycling_shortfall"], "10.000")
        self.assertEqual(result["newly_applied"], [
            {"certificate_id": "C2", "tonnes": "170.000"},
            {"certificate_id": "C1", "tonnes": "20.000", "source_category": "I"},
        ])
        self.assertEqual(c1.applied_tonnes, Decimal("20.000"))
        again = self.allocate_ii(date(2026, 6, 2))
        self.assertEqual(again["newly_applied"], [])
        self.assertEqual(again["cross_category_applied"], "20.000")

    def test_new_own_stock_precedes_remaining_annual_substitution_allowance(self):
        self.certificate("OWN1", "II", "160")
        self.certificate("SUB1", "I", "7")
        self.assertEqual(self.allocate_ii()["cross_category_applied"], "7.000")

        extra = self.certificate("SUB2", "I", "30")
        self.certificate("OWN2", "II", "10")
        result = self.allocate_ii(date(2026, 6, 2))
        self.assertEqual(result["newly_applied"], [
            {"certificate_id": "OWN2", "tonnes": "10.000"},
            {"certificate_id": "SUB2", "tonnes": "13.000", "source_category": "I"},
        ])
        self.assertEqual(result["recycling_shortfall"], "10.000")
        self.assertEqual(extra.valid_tonnes - extra.applied_tonnes, Decimal("17"))
        trace = self.states[("P1", 2026, "II")]["rule_evaluations"]
        self.assertEqual(trace[-1]["outcome"], "LIMIT_REACHED")

    def test_substitution_stops_at_shortfall_even_with_allowance_left(self):
        self.certificate("OWN", "II", "199")
        extra = self.certificate("SUB", "I", "30")
        result = self.allocate_ii()
        self.assertEqual(result["cross_category_applied"], "1.000")
        self.assertEqual(extra.applied_tonnes, Decimal("1"))
        self.assertEqual(result["recycling_shortfall"], "0.000")
        trace = self.states[("P1", 2026, "II")]["rule_evaluations"]
        self.assertFalse(any(row["event"] == "CROSS_CATEGORY_STOP" for row in trace))

    def test_unused_carried_ii_blocks_substitution_under_provisional_policy(self):
        day = date(2026, 3, 31)
        old = self.processor.issue("OLD", "II", "25", "RECYCLING", False, day)
        old.list_for_trade(day)
        transfer_certificate(old, "P1", day, "100")
        self.certificates["OLD"] = old
        extra = self.certificate("SUB", "I", "20")
        self.allocate_ii()
        self.assertEqual(old.applied_tonnes, Decimal("20"))
        self.assertEqual(extra.applied_tonnes, Decimal("0"))
        trace = self.states[("P1", 2026, "II")]["rule_evaluations"]
        self.assertEqual(trace[-1]["outcome"], "CATEGORY_II_REMAINING")

    def test_category_i_not_used_when_category_ii_fulfils_target(self):
        self.certificate("C2", "II", "200")
        c1 = self.certificate("C1", "I", "20")
        result = self.allocate_ii()
        self.assertEqual(result["cross_category_applied"], "0.000")
        self.assertEqual(c1.applied_tonnes, Decimal("0.000"))

    def test_cross_category_use_leaves_only_unused_tonnes_for_category_i(self):
        self.certificate("C2", "II", "170")
        c1 = self.certificate("C1", "I", "35")
        self.allocate_ii()
        self.pibo.record_quantity(2024, "I", "100")
        self.pibo.record_quantity(2025, "I", "100")
        self.pibo.record_quantity(2026, "I", "0")
        result = allocate_category_i(self.pibo, self.certificates, 2026, 2, date(2026, 6, 2), self.states)
        self.assertEqual(result["recycling_applied"], "15.000")
        self.assertEqual(c1.applied_tonnes, Decimal("35.000"))

    def test_fractional_cap_is_conservatively_floored(self):
        small = Pibo("P2", "Small", "Producer")
        small.record_quantity(2024, "II", "0.003")
        small.record_quantity(2025, "II", "0.003")
        self.certificate("C1", "I", "1", owner="P2")
        result = allocate_category_ii(small, self.certificates, 2026, 1, date(2026, 6, 1), {})
        self.assertEqual(result["recycling_target"], "0.001")
        self.assertEqual(result["cross_category_limit"], "0.000")
        self.assertEqual(result["cross_category_applied"], "0.000")

    def test_rc_certificate_waits_until_category_i_rc_obligation_satisfied(self):
        rc = self.certificate("RC", "I", "40", rc=True)
        first = self.allocate_ii()
        self.assertEqual(first["cross_category_applied"], "0.000")
        for year in (2024, 2025, 2026):
            self.pibo.record_quantity(year, "I", "0")
        allocate_category_i(self.pibo, self.certificates, 2026, 2, date(2026, 6, 1), self.states)
        second = self.allocate_ii(date(2026, 6, 2))
        self.assertEqual(second["cross_category_applied"], "20.000")
        self.assertEqual(rc.applied_tonnes, Decimal("20.000"))

    def test_unmet_rc_obligation_blocks_rc_cross_use(self):
        for year in (2024, 2025, 2026):
            self.pibo.record_quantity(year, "I", "100")
        self.certificate("RC", "I", "20", rc=True)
        state = allocate_category_i(self.pibo, self.certificates, 2026, 2, date(2026, 6, 1), self.states)
        self.assertEqual(state["rc_shortfall"], "10.000")
        self.assertEqual(self.allocate_ii(date(2026, 6, 2))["cross_category_applied"], "0.000")

    def test_wrong_owner_or_eol_is_not_substituted(self):
        self.certificate("OTHER", "I", "20", owner="P2")
        self.certificate("EOL", "I", "20", kind="EOL")
        self.assertEqual(self.allocate_ii()["cross_category_applied"], "0.000")

    def test_prevents_backdating_across_categories(self):
        self.certificate("C1", "I", "20")
        self.allocate_ii(date(2026, 6, 2))
        for year in (2024, 2025, 2026):
            self.pibo.record_quantity(year, "I", "100")
        with self.assertRaises(ValueError):
            allocate_category_i(self.pibo, self.certificates, 2026, 2, date(2026, 6, 1), self.states)

    def test_example_command_file(self):
        root = Path(__file__).resolve().parent.parent
        completed = subprocess.run([sys.executable, "-m", "src.main", "examples/cross_category.jsonl"],
                                   cwd=root, text=True, capture_output=True, check=True)
        results = [json.loads(line) for line in completed.stdout.splitlines()]
        self.assertEqual(results[-2]["cross_category_applied"], "20.000")
        self.assertEqual(results[-2]["recycling_shortfall"], "10.000")
        self.assertEqual(results[-1]["newly_applied"], [])


if __name__ == "__main__":
    unittest.main()

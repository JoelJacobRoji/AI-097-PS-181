import json
import subprocess
import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.certificates.allocation import allocate_category_ii
from src.certificates.processor import Processor
from src.certificates.trading import transfer_certificate
from src.compliance.pibo import Pibo


class CategoryIIAllocationTests(unittest.TestCase):
    def setUp(self):
        self.pibo = Pibo("P1", "Example", "Producer")
        self.pibo.record_quantity(2024, "II", "100")
        self.pibo.record_quantity(2025, "II", "100")
        self.processor = Processor("R1", "Processor", "500")
        self.certificates = {}
        self.states = {}

    def certificate(self, cert_id, amount, generated, rc=False, owner="P1", category="II", kind="RECYCLING"):
        cert = self.processor.issue(cert_id, category, amount, kind, rc, generated)
        cert.list_for_trade(generated)
        transfer_certificate(cert, owner, generated, "100")
        self.certificates[cert_id] = cert
        return cert

    def allocate(self, day=date(2026, 6, 1), fy=2026, fy_number=2):
        return allocate_category_ii(self.pibo, self.certificates, fy, fy_number, day, self.states)

    def test_date_before_type_then_id_breaks_ties(self):
        self.certificate("B", "10", date(2026, 4, 1))
        self.certificate("A", "10", date(2026, 4, 1))
        self.certificate("C", "10", date(2026, 4, 1), rc=True)
        self.certificate("D", "10", date(2026, 5, 1), rc=True)
        result = self.allocate()
        self.assertEqual([item["certificate_id"] for item in result["newly_applied"]], ["C", "A", "B", "D"])
        self.assertEqual(result["total_applied"], "40.000")
        self.assertEqual(result["recycling_shortfall"], "0.000")

    def test_partial_use_and_repeat_do_not_double_count(self):
        cert = self.certificate("C1", "50", date(2026, 4, 1))
        first = self.allocate()
        second = self.allocate(date(2026, 6, 2))
        self.assertEqual(first["total_applied"], "40.000")
        self.assertEqual(cert.applied_tonnes, Decimal("40.000"))
        self.assertEqual(cert.valid_tonnes - cert.applied_tonnes, Decimal("10.000"))
        self.assertEqual(second["newly_applied"], [])
        self.assertEqual(second["total_applied"], "40.000")
        with self.assertRaises(ValueError):
            transfer_certificate(cert, "P2", date(2026, 6, 2), "100")

    def test_new_certificate_reduces_a_previously_recorded_shortfall(self):
        self.certificate("C1", "20", date(2026, 4, 1))
        first = self.allocate(date(2026, 5, 1))
        self.assertEqual(first["recycling_shortfall"], "20.000")
        self.certificate("C2", "20", date(2026, 6, 1))
        second = self.allocate(date(2026, 6, 1))
        self.assertEqual(second["newly_applied"], [{"certificate_id": "C2", "tonnes": "20.000"}])
        self.assertEqual(second["total_applied"], "40.000")
        self.assertEqual(second["recycling_shortfall"], "0.000")

    def test_br03_rejects_only_own_usable_eol_and_continues(self):
        day = date(2026, 4, 1)
        eol = self.certificate("E", "10", day, kind="EOL")
        self.certificate("OTHER", "10", day, kind="EOL", owner="P2")
        self.certificate("R", "10", day)
        self.certificate("FUTURE", "10", date(2026, 7, 1), kind="EOL")
        self.allocate()
        state = self.states[("P1", 2026, "II")]
        checks = [(row["certificate_id"], row["outcome"])
                  for row in state["rule_evaluations"] if row["rule_id"] == "BR-03"]
        self.assertEqual(checks, [("E", "REJECTED")])
        self.assertEqual([row["certificate_id"] for row in state["applications"]], ["R"])
        self.assertEqual(eol.applied_tonnes, 0)
        self.assertEqual(eol.status, "TRANSFERRED")

    def test_other_owner_category_eol_and_future_certificate_are_not_used(self):
        self.certificate("C1", "10", date(2026, 4, 1), owner="P2")
        self.certificate("C2", "10", date(2026, 4, 1), category="III")
        self.certificate("C3", "10", date(2026, 4, 1), kind="EOL")
        self.certificate("C4", "10", date(2026, 7, 1))
        result = self.allocate()
        self.assertEqual(result["total_applied"], "0.000")
        self.assertEqual(result["recycling_shortfall"], "40.000")

    def test_previous_year_certificate_is_limited_to_ten_percent(self):
        self.certificate("C1", "20", date(2025, 5, 1))
        result = self.allocate()
        self.assertEqual(result["total_applied"], "4.000")
        self.assertEqual(result["carry_forward_applied"], "4.000")
        self.assertEqual(result["recycling_shortfall"], "36.000")

    def test_cannot_change_fy_number_or_backdate_after_allocation(self):
        self.certificate("C1", "10", date(2026, 4, 1))
        self.allocate()
        with self.assertRaises(ValueError):
            self.allocate(date(2026, 6, 2), fy_number=3)
        with self.assertRaises(ValueError):
            self.allocate(date(2026, 5, 1))

    def test_requested_fy_must_match_allocation_date(self):
        with self.assertRaises(ValueError):
            self.allocate(date(2027, 4, 1))

    def test_example_file_end_to_end(self):
        root = Path(__file__).resolve().parent.parent
        completed = subprocess.run([sys.executable, "-m", "src.main", "examples/category_ii_allocation.jsonl"],
                                   cwd=root, text=True, capture_output=True, check=True)
        results = [json.loads(line) for line in completed.stdout.splitlines()]
        self.assertEqual(results[-2]["recycling_target"], "40.000")
        self.assertEqual(results[-2]["newly_applied"], [
            {"certificate_id": "C2", "tonnes": "20.000"},
            {"certificate_id": "C1", "tonnes": "20.000"},
        ])
        self.assertEqual(results[-1]["newly_applied"], [])
        self.assertEqual(results[-1]["recycling_shortfall"], "0.000")


if __name__ == "__main__":
    unittest.main()

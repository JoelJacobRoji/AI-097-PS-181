import json
import subprocess
import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.certificates.allocation import allocate_category_i
from src.certificates.processor import Processor
from src.certificates.trading import transfer_certificate
from src.compliance.pibo import Pibo


class CategoryIAllocationTests(unittest.TestCase):
    def setUp(self):
        self.pibo = Pibo("P1", "Example", "Producer")
        for year in (2024, 2025, 2026):
            self.pibo.record_quantity(year, "I", "100")
        self.processor = Processor("R1", "Processor", "500")
        self.certificates = {}
        self.states = {}

    def certificate(self, cert_id, amount, generated, rc=False, owner="P1", category="I", kind="RECYCLING"):
        cert = self.processor.issue(cert_id, category, amount, kind, rc, generated)
        cert.list_for_trade(generated)
        transfer_certificate(cert, owner, generated, "100")
        self.certificates[cert_id] = cert
        return cert

    def allocate(self, on_date=date(2026, 6, 1), fy_number=1):
        return allocate_category_i(self.pibo, self.certificates, 2026, fy_number, on_date, self.states)

    def test_rc_first_then_excess_without_double_counting(self):
        rc = self.certificate("RC1", "40", date(2026, 4, 1), rc=True)
        self.certificate("P1", "30", date(2026, 4, 1))
        result = self.allocate()
        self.assertEqual(result["rc_target"], "30.000")
        self.assertEqual(result["rc_applied"], "30.000")
        self.assertEqual(result["rc_shortfall"], "0.000")
        self.assertEqual(result["recycling_target"], "50.000")
        self.assertEqual(result["recycling_applied"], "40.000")
        self.assertEqual(result["recycling_shortfall"], "10.000")
        self.assertEqual(rc.applied_tonnes, Decimal("40.000"))
        self.assertEqual(result["newly_applied"], [
            {"certificate_id": "RC1", "purpose": "RC", "tonnes": "30.000"},
            {"certificate_id": "RC1", "purpose": "RECYCLING", "tonnes": "10.000"},
            {"certificate_id": "P1", "purpose": "RECYCLING", "tonnes": "30.000"},
        ])
        self.assertEqual(self.allocate(date(2026, 6, 2))["newly_applied"], [])
        recorded = self.states[("P1", 2026, "I")]["applications"]
        self.assertEqual([(entry["certificate_id"], entry["purpose"], entry["tonnes"]) for entry in recorded],
                         [("RC1", "RC", "30.000"), ("RC1", "RECYCLING", "10.000"),
                          ("P1", "RECYCLING", "30.000")])

    def test_one_kg_spillover_after_later_rc_delivery_is_used_once(self):
        # 30% of 99.997 t rounds to a 29.999 t RC target.
        pibo = Pibo("P1", "Example", "Producer")
        pibo.record_quantity(2024, "I", "100")
        pibo.record_quantity(2025, "I", "100")
        pibo.record_quantity(2026, "I", "99.997")

        def allocate(day):
            return allocate_category_i(pibo, self.certificates, 2026, 1,
                                       date(2026, 6, day), self.states)

        first = self.certificate("A", "29", date(2026, 5, 1), rc=True)
        self.assertEqual(allocate(1)["rc_shortfall"], "0.999")
        second = self.certificate("B", "1", date(2026, 6, 2), rc=True)
        result = allocate(2)
        self.assertEqual(result["rc_shortfall"], "0.000")
        self.assertEqual(result["newly_applied"], [
            {"certificate_id": "B", "purpose": "RC", "tonnes": "0.999"},
            {"certificate_id": "B", "purpose": "RECYCLING", "tonnes": "0.001"},
        ])
        self.assertEqual(allocate(3)["newly_applied"], [])
        self.assertEqual(first.applied_tonnes + second.applied_tonnes, Decimal("30"))

    def test_exact_rc_match_leaves_no_recycling_credit(self):
        self.certificate("RC", "30", date(2026, 5, 1), rc=True)
        result = self.allocate()
        self.assertEqual(result["rc_shortfall"], "0.000")
        self.assertEqual(result["recycling_applied"], "0.000")
        self.assertEqual(result["recycling_shortfall"], "50.000")

    def test_plain_cannot_satisfy_rc_even_if_recycling_is_fulfilled(self):
        self.certificate("RC1", "20", date(2026, 4, 1), rc=True)
        self.certificate("P1", "50", date(2026, 4, 1))
        result = self.allocate()
        self.assertEqual(result["rc_shortfall"], "10.000")
        self.assertEqual(result["recycling_shortfall"], "0.000")

    def test_rc_first_even_when_plain_certificate_is_older(self):
        self.certificate("P1", "30", date(2026, 4, 1))
        self.certificate("RC1", "40", date(2026, 5, 1), rc=True)
        result = self.allocate()
        self.assertEqual([(x["certificate_id"], x["purpose"]) for x in result["newly_applied"]],
                         [("RC1", "RC"), ("P1", "RECYCLING"), ("RC1", "RECYCLING")])

    def test_br03_rejects_only_own_usable_eol_and_continues(self):
        day = date(2026, 4, 1)
        eol = self.certificate("E", "10", day, kind="EOL")
        self.certificate("OTHER", "10", day, kind="EOL", owner="P2")
        self.certificate("R", "10", day)
        self.certificate("FUTURE", "10", date(2026, 7, 1), kind="EOL")
        self.allocate()
        state = self.states[("P1", 2026, "I")]
        checks = [(row["certificate_id"], row["outcome"])
                  for row in state["rule_evaluations"] if row["rule_id"] == "BR-03"]
        self.assertEqual(checks, [("E", "REJECTED")])
        self.assertEqual([row["certificate_id"] for row in state["applications"]], ["R"])
        self.assertEqual(eol.applied_tonnes, 0)
        self.assertEqual(eol.status, "TRANSFERRED")

    def test_other_owner_category_eol_and_future_are_not_used(self):
        self.certificate("OTHER", "10", date(2026, 4, 1), rc=True, owner="P2")
        self.certificate("CATII", "10", date(2026, 4, 1), rc=True, category="II")
        self.certificate("EOL", "10", date(2026, 4, 1), rc=True, kind="EOL")
        self.certificate("FUTURE", "10", date(2026, 7, 1), rc=True)
        result = self.allocate()
        self.assertEqual(result["rc_shortfall"], "30.000")
        self.assertEqual(result["recycling_shortfall"], "50.000")

    def test_later_rc_certificate_reduces_remaining_shortfall(self):
        self.certificate("RC1", "20", date(2026, 4, 1), rc=True)
        first = self.allocate(date(2026, 5, 1))
        self.certificate("RC2", "10", date(2026, 6, 1), rc=True)
        second = self.allocate(date(2026, 6, 1))
        self.assertEqual(first["rc_shortfall"], "10.000")
        self.assertEqual(second["rc_shortfall"], "0.000")
        self.assertEqual(second["newly_applied"], [{"certificate_id": "RC2", "purpose": "RC", "tonnes": "10.000"}])

    def test_prevents_changed_obligation_or_backdated_allocation(self):
        self.allocate()
        with self.assertRaises(ValueError):
            self.allocate(date(2026, 6, 2), fy_number=2)
        with self.assertRaises(ValueError):
            self.allocate(date(2026, 5, 1))

    def test_example_command_file(self):
        root = Path(__file__).resolve().parent.parent
        completed = subprocess.run([sys.executable, "-m", "src.main", "examples/category_i_allocation.jsonl"],
                                   cwd=root, text=True, capture_output=True, check=True)
        results = [json.loads(line) for line in completed.stdout.splitlines()]
        self.assertEqual(results[-2]["rc_applied"], "30.000")
        self.assertEqual(results[-2]["recycling_applied"], "40.000")
        self.assertEqual(results[-2]["recycling_shortfall"], "10.000")
        self.assertEqual(results[-1]["newly_applied"], [])


if __name__ == "__main__":
    unittest.main()

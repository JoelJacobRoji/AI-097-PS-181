import json
import subprocess
import sys
import unittest
from copy import deepcopy
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.certificates.allocation import allocate_category_iii
from src.certificates.processor import Processor
from src.certificates.trading import transfer_certificate
from src.compliance.pibo import Pibo


class CategoryIIIAllocationTests(unittest.TestCase):
    def setUp(self):
        self.pibo = Pibo("P1", "Example", "Producer")
        self.pibo.record_quantity(2024, "III", "200")
        self.pibo.record_quantity(2025, "III", "200")
        self.processor = Processor("R1", "Processor", "500")
        self.certificates = {}
        self.states = {}

    def certificate(self, cert_id, amount, generated, kind="RECYCLING", rc=False, owner="P1"):
        cert = self.processor.issue(cert_id, "III", amount, kind, rc, generated)
        cert.list_for_trade(generated)
        transfer_certificate(cert, owner, generated, "100")
        self.certificates[cert_id] = cert
        return cert

    def allocate(self, on_date=date(2026, 6, 1)):
        return allocate_category_iii(self.pibo, self.certificates, 2026, 3, on_date, self.states)

    def test_br08_order_is_independent_of_input_when_target_runs_out(self):
        # Target is 100 t. Earlier dates beat type, and IDs break equal-type ties.
        self.certificate("X", "10", date(2026, 3, 31))
        self.certificate("Y", "10", date(2026, 4, 1), kind="EOL")
        self.certificate("A", "20", date(2026, 5, 1), kind="EOL")
        self.certificate("C", "30", date(2026, 5, 1))
        self.certificate("B", "30", date(2026, 5, 1))
        self.certificate("Z", "30", date(2026, 5, 1), rc=True)

        for order in ("ACBZYX", "XYZBCA", "BYCXAZ"):
            with self.subTest(order=order):
                # Allocation consumes balances, so each run needs fresh records.
                records = deepcopy({key: self.certificates[key] for key in order})
                result = allocate_category_iii(
                    self.pibo, records, 2026, 3, date(2026, 6, 1), {}
                )
                applied = [(row["certificate_id"], row["tonnes"])
                           for row in result["newly_applied"]]
                self.assertEqual(applied, [
                    ("X", "10.000"), ("Y", "10.000"), ("Z", "30.000"),
                    ("B", "30.000"), ("C", "20.000"),
                ])
                self.assertEqual(records["A"].applied_tonnes, Decimal("0"))

    def test_eol_limit_exactly_40_percent_and_recycling_fulfils_rest(self):
        eol = self.certificate("E1", "50", date(2026, 4, 1), kind="EOL")
        self.certificate("R1", "60", date(2026, 4, 1))
        result = self.allocate()
        self.assertEqual(result["recycling_target"], "100.000")
        self.assertEqual(result["eol_limit"], "40.000")
        self.assertEqual(result["eol_applied"], "40.000")
        self.assertEqual(result["total_applied"], "100.000")
        self.assertEqual(result["recycling_shortfall"], "0.000")
        self.assertEqual(eol.applied_tonnes, Decimal("40.000"))
        self.assertEqual([row["certificate_id"] for row in result["newly_applied"]], ["R1", "E1"])

    def test_eol_cap_persists_across_commands(self):
        self.certificate("E1", "50", date(2026, 4, 1), kind="EOL")
        first = self.allocate()
        second = self.allocate(date(2026, 6, 2))
        self.assertEqual(first["eol_applied"], "40.000")
        self.assertEqual(first["recycling_shortfall"], "60.000")
        self.assertEqual(second["newly_applied"], [])
        self.assertEqual(second["eol_applied"], "40.000")

    def test_older_eol_is_considered_before_newer_recycling(self):
        self.certificate("E1", "20", date(2026, 4, 1), kind="EOL")
        self.certificate("R1", "80", date(2026, 5, 1))
        result = self.allocate()
        self.assertEqual([row["certificate_id"] for row in result["newly_applied"]], ["E1", "R1"])

    def test_rc_flagged_eol_is_excluded_pending_clarification(self):
        self.certificate("E1", "10", date(2026, 4, 1), kind="EOL", rc=True)
        result = self.allocate()
        self.assertEqual(result["total_applied"], "0.000")

    def test_example_file_end_to_end(self):
        root = Path(__file__).resolve().parent.parent
        completed = subprocess.run([sys.executable, "-m", "src.main", "examples/category_iii_allocation.jsonl"],
                                   cwd=root, text=True, capture_output=True, check=True)
        result = json.loads(completed.stdout.splitlines()[-1])
        self.assertEqual(result["eol_applied"], "40.000")
        self.assertEqual(result["recycling_shortfall"], "0.000")

    def test_eol_limit_is_floored_to_avoid_exceeding_exact_cap(self):
        pibo = Pibo("P2", "Small PIBO", "Producer")
        pibo.record_quantity(2024, "III", "0.003")
        pibo.record_quantity(2025, "III", "0.003")
        result = allocate_category_iii(pibo, {}, 2026, 1, date(2026, 6, 1), {})
        self.assertEqual(result["recycling_target"], "0.001")
        self.assertEqual(result["eol_limit"], "0.000")


if __name__ == "__main__":
    unittest.main()

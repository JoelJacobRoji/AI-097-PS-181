"""Exercise the provisional revocation and one-partial-trade policies."""

import json
import unittest
from datetime import date
from decimal import Decimal

from certificate_management.lifecycle import record_transfer
from src.certificates.processor import Processor
from src.main import run_commands


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


def setup(issued="15", capacity="15"):
    return [
        {"command": "REGISTER_PIBO", "id": "P1", "name": "Buyer", "type": "Producer"},
        {"command": "REGISTER_PROCESSOR", "id": "R1", "name": "Recycler", "annual_capacity": capacity},
        {"command": "ISSUE_CERTIFICATE", "id": "C1", "processor_id": "R1", "category": "II",
         "tonnes": issued, "type": "RECYCLING", "rc_flag": False, "generation_date": "2026-05-01"},
        {"command": "LIST_CERTIFICATE", "certificate_id": "C1", "on_date": "2026-05-02"},
    ]


def trade(**changes):
    return {"command": "TRANSFER_CERTIFICATE", "certificate_id": "C1", "buyer_id": "P1",
            "on_date": "2026-05-03", "trade_value": "10000", **changes}


def status(identifier="C1", day="2026-05-03"):
    return {"command": "GET_CERTIFICATE_STATUS", "certificate_id": identifier, "on_date": day}


class FinalCertificateOperationTests(unittest.TestCase):
    def test_direct_lifecycle_cannot_transfer_partial_lot_without_a_remainder(self):
        day = date(2026, 5, 1)
        cert = Processor("R1", "Recycler", "15").issue("C1", "II", "15", "RECYCLING", False, day)
        cert.list_for_trade(day)
        with self.assertRaisesRegex(ValueError, "remainder"):
            record_transfer(cert, "P1", day, "6")
        self.assertEqual(cert.status, "LISTED")
        self.assertEqual(cert.valid_tonnes, Decimal("15"))
        remainder = record_transfer(cert, "P1", day, "6", "REST")
        self.assertEqual(cert.valid_tonnes, Decimal("6"))
        self.assertEqual(remainder.valid_tonnes, Decimal("9"))

    def test_partial_trade_preserves_capacity_and_separates_seller_balance(self):
        partial = trade(tonnes="6", remainder_certificate_id="REST")
        attempts = [status(), status("REST"),
                    {"command": "LIST_CERTIFICATE", "certificate_id": "REST", "on_date": "2026-05-03"},
                    trade(), status("REST")]
        results = run(setup(issued="20", capacity="15") + [partial] + attempts)
        self.assertEqual(results[4]["transferred_tonnes"], "6.000")
        self.assertEqual(results[4]["remainder_tonnes"], "9.000")
        self.assertEqual(results[4]["seller_processor_id"], "R1")
        self.assertEqual(results[4]["total_fee"], "59.00000")
        self.assertEqual((results[5]["valid_tonnes"], results[5]["invalid_tonnes"]), ("6.000", "0.000"))
        self.assertEqual((results[6]["valid_tonnes"], results[6]["invalid_tonnes"]), ("9.000", "5.000"))
        self.assertIsNone(results[6]["owner_id"])
        self.assertEqual(results[6]["parent_certificate_id"], "C1")
        self.assertTrue(results[6]["retained_after_partial_trade"])
        self.assertEqual(results[7]["rule_id"], "BR-12")
        self.assertEqual(results[8]["rule_id"], "BR-12")
        self.assertEqual(results[9]["valid_tonnes"], "9.000")

    def test_invalid_partial_requests_do_not_transfer_or_consume_stock(self):
        invalid = [trade(tonnes="0", remainder_certificate_id="REST"),
                   trade(tonnes="1.5", remainder_certificate_id="REST"),
                   trade(tonnes="16", remainder_certificate_id="REST"),
                   trade(tonnes="6"), trade(tonnes="6", remainder_certificate_id="C1")]
        rows = run(setup() + invalid + [status(), trade(tonnes="6", remainder_certificate_id="REST")])
        self.assertTrue(all("error" in row for row in rows[4:9]), rows)
        self.assertEqual(rows[9]["status"], "LISTED")
        self.assertEqual(rows[9]["valid_tonnes"], "15.000")
        self.assertEqual(rows[10]["transferred_tonnes"], "6.000")

    def test_partial_split_does_not_restore_processor_capacity(self):
        new_issue = {"command": "ISSUE_CERTIFICATE", "id": "C2", "processor_id": "R1",
                     "category": "II", "tonnes": "1", "type": "RECYCLING", "rc_flag": False,
                     "generation_date": "2026-05-04"}
        rows = run(setup(issued="20", capacity="15") +
                   [trade(tonnes="6", remainder_certificate_id="REST"), new_issue])
        self.assertEqual(rows[-1]["valid_tonnes"], "0.000")
        self.assertEqual(rows[-1]["invalid_tonnes"], "1.000")

    def test_partial_trade_after_expiry_does_not_create_a_remainder(self):
        attempt = trade(tonnes="6", remainder_certificate_id="REST", on_date="2028-04-01")
        rows = run(setup() + [attempt, status(day="2028-04-01"), status("REST", "2028-04-01")])
        self.assertEqual(rows[-3]["rule_id"], "BR-05")
        self.assertEqual(rows[-2]["status"], "EXPIRED")
        self.assertIn("not registered", rows[-1]["error"])

    def test_revocation_blocks_use_and_is_terminal(self):
        revoke = {"command": "REVOKE_CERTIFICATE", "certificate_id": "C1", "on_date": "2026-05-03"}
        results = run(setup() + [revoke, status(), trade(), revoke])
        self.assertEqual(results[4]["status"], "REVOKED")
        self.assertEqual(results[5]["revoked_on"], "2026-05-03")
        self.assertIn("error", results[6])
        self.assertIn("error", results[7])
        self.assertIsNone(results[7]["rule_id"])
        self.assertEqual(results[7]["rule_id_status"], "UNRESOLVED")

    def test_unmapped_trade_input_error_is_explicit(self):
        rows = run(setup() + [trade(trade_value="-1"), trade()])
        self.assertIsNone(rows[-2]["rule_id"])
        self.assertEqual(rows[-2]["rule_id_status"], "UNRESOLVED")
        self.assertEqual(rows[-1]["status"], "TRANSFERRED")

    def test_revoked_transferred_certificate_cannot_be_allocated(self):
        quantities = [{"command": "RECORD_QUANTITY", "pibo_id": "P1", "fy_start_year": year,
                       "category": "II", "tonnes": "20"} for year in (2024, 2025)]
        revoke = {"command": "REVOKE_CERTIFICATE", "certificate_id": "C1", "on_date": "2026-05-04"}
        allocation = {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P1", "fy_start_year": 2026,
                      "fy_number": 1, "on_date": "2026-05-05"}
        results = run(setup() + quantities + [trade(), revoke, allocation])
        self.assertEqual(results[-2]["status"], "REVOKED")
        self.assertEqual(results[-1]["total_applied"], "0.000")

    def test_partial_lot_integrates_with_allocation_and_rule_reporting(self):
        quantities = [{"command": "RECORD_QUANTITY", "pibo_id": "P1", "fy_start_year": year,
                       "category": "II", "tonnes": "20"} for year in (2024, 2025)]
        allocation = {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P1", "fy_start_year": 2026,
                      "fy_number": 1, "on_date": "2026-05-04"}
        query = {"command": "GET_COMPLIANCE_STATEMENT", "pibo_id": "P1", "fy_start_year": 2026,
                 "fy_number": 1}
        rows = run(setup() + quantities + [trade(tonnes="6", remainder_certificate_id="REST"),
                                           allocation, query, status("REST", "2026-05-04")])
        self.assertFalse(any("error" in row for row in rows), rows)
        self.assertEqual(rows[-3]["total_applied"], "6.000")
        self.assertEqual(rows[-2]["applications"][0]["certificate_id"], "C1")
        self.assertIn("BR-12", rows[-2]["certificate_rule_ids"]["C1"])
        self.assertEqual(rows[-1]["unused_valid_tonnes"], "9.000")

    def test_retained_remainder_can_be_revoked_without_changing_buyer_lot(self):
        revoke = {"command": "REVOKE_CERTIFICATE", "certificate_id": "REST", "on_date": "2026-05-03"}
        rows = run(setup() + [trade(tonnes="6", remainder_certificate_id="REST"), revoke,
                              status(), status("REST")])
        self.assertEqual(rows[-3]["status"], "REVOKED")
        self.assertEqual(rows[-2]["status"], "TRANSFERRED")
        self.assertEqual(rows[-2]["valid_tonnes"], "6.000")
        self.assertEqual(rows[-1]["status"], "REVOKED")

    def test_revocation_rejects_used_certificate_without_erasing_history(self):
        quantities = [{"command": "RECORD_QUANTITY", "pibo_id": "P1", "fy_start_year": year,
                       "category": "II", "tonnes": "20"} for year in (2024, 2025)]
        allocation = {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P1", "fy_start_year": 2026,
                      "fy_number": 1, "on_date": "2026-05-04"}
        revoke = {"command": "REVOKE_CERTIFICATE", "certificate_id": "C1", "on_date": "2026-05-05"}
        rows = run(setup() + quantities + [trade(), allocation, revoke, status(day="2026-05-05")])
        self.assertEqual(rows[-3]["total_applied"], "6.000")
        self.assertIn("error", rows[-2])
        self.assertEqual(rows[-1]["status"], "APPLIED")
        self.assertEqual(rows[-1]["applied_tonnes"], "6.000")

    def test_whole_lot_trade_remains_compatible(self):
        rows = run(setup() + [trade(), status()])
        self.assertEqual(rows[-2]["status"], "TRANSFERRED")
        self.assertEqual(rows[-1]["valid_tonnes"], "15.000")
        self.assertFalse(rows[-1]["retained_after_partial_trade"])


if __name__ == "__main__":
    unittest.main()

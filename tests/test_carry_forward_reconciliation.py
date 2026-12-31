"""Compare recorded carry-forward use with source-year snapshots."""

import json
import unittest
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

from src.compliance.carry_forward_reconciliation import reconcile_carry_forward
from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def example(name="carry_forward_reconciliation.jsonl"):
    return [json.loads(line) for line in (ROOT / "examples" / name).read_text(encoding="utf-8").splitlines()]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


def reconcile(year=2027):
    return {"command": "RECONCILE_CARRY_FORWARD", "pibo_id": "P1", "fy_start_year": year}


class CarryForwardReconciliationTests(unittest.TestCase):
    def test_carry_limit_then_new_certificate_and_deferral_are_consistent(self):
        commands = example()[:-1]
        commands.extend([
            {"command": "ISSUE_CERTIFICATE", "id": "NEW", "processor_id": "R1", "category": "II",
             "tonnes": "43", "type": "RECYCLING", "rc_flag": False, "generation_date": "2027-05-02"},
            {"command": "LIST_CERTIFICATE", "certificate_id": "NEW", "on_date": "2027-05-02"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "NEW", "buyer_id": "P1",
             "on_date": "2027-05-02", "trade_value": "43000"},
            {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P1", "fy_start_year": 2027,
             "fy_number": 3, "on_date": "2027-05-02"},
            reconcile(),
            {"command": "CLOSE_RECYCLING_YEAR", "pibo_id": "P1", "category": "II",
             "fy_start_year": 2027, "on_date": "2028-03-31", "request_deferral": True},
        ])
        results = run(commands)
        self.assertFalse(any("error" in item for item in results), results)
        allocation, review, closed = results[-3:]
        self.assertEqual(allocation["carry_forward_applied"], "5.000")
        self.assertEqual(allocation["total_applied"], "48.000")
        self.assertEqual(review["review_status"], "MATCHES_RECORDED_DATA")
        self.assertEqual(review["eligibility_status"], "NOT_VERIFIED")
        self.assertEqual(closed["shortfall"], "2.000")
        self.assertTrue(closed["deferred"])
        self.assertEqual(closed["ec_payable"], "0")

    def test_recorded_use_matches_snapshot_and_destination_cap(self):
        results = run(example())
        self.assertFalse(any("error" in item for item in results), results)
        report = results[-1]
        self.assertEqual(report["report_status"], "PROVISIONAL_RECONCILIATION")
        self.assertEqual(report["eligibility_status"], "NOT_VERIFIED")
        self.assertEqual(report["review_status"], "MATCHES_RECORDED_DATA")
        self.assertEqual(report["cap_checks"][0]["carry_limit"], "5.000")
        self.assertEqual(report["cap_checks"][0]["recorded_carried_tonnes"], "5.000")
        self.assertEqual(report["certificates"][0]["snapshot_tonnes"], "10.000")
        self.assertEqual(report["certificates"][0]["applied_tonnes"], "5.000")
        self.assertEqual(report["certificates"][0]["status"], "MATCHES_RECORDED_SNAPSHOT")

    def test_missing_snapshot_is_unverified_not_a_zero_balance(self):
        commands = [item for item in example() if item["command"] != "SNAPSHOT_UNUSED_CERTIFICATES"]
        result = run(commands)[-1]
        self.assertEqual(result["review_status"], "REVIEW_REQUIRED")
        self.assertEqual(result["certificates"][0]["status"], "NO_SOURCE_SNAPSHOT")
        self.assertIsNone(result["certificates"][0]["snapshot_tonnes"])

    def test_certificate_added_after_snapshot_is_reported(self):
        commands = example()
        commands[6]["tonnes"] = "40"
        later_data = [
            {"command": "ISSUE_CERTIFICATE", "id": "LATE", "processor_id": "R1", "category": "II",
             "tonnes": "10", "type": "RECYCLING", "rc_flag": False, "generation_date": "2026-06-01"},
            {"command": "LIST_CERTIFICATE", "certificate_id": "LATE", "on_date": "2026-06-02"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "LATE", "buyer_id": "P1",
             "on_date": "2026-06-03", "trade_value": "10000"},
        ]
        results = run(commands[:12] + later_data + commands[12:])
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[-1]["review_status"], "REVIEW_REQUIRED")
        self.assertEqual(results[-1]["certificates"][0]["certificate_id"], "LATE")
        self.assertEqual(results[-1]["certificates"][0]["status"], "NOT_IN_SOURCE_SNAPSHOT")

    def test_category_i_certificate_use_is_combined_across_destinations(self):
        commands = example("category_i_year_end.jsonl")[:15]
        commands[7]["tonnes"] = "30"
        commands[8]["tonnes"] = "60"
        quantities = [
            {"command": "RECORD_QUANTITY", "pibo_id": "P1", "fy_start_year": year,
             "category": "II", "tonnes": "100"} for year in (2025, 2026)]
        snapshot = {"command": "SNAPSHOT_UNUSED_CERTIFICATES", "pibo_id": "P1", "category": "I",
                    "fy_start_year": 2026, "on_date": "2027-03-31"}
        allocation_i = {"command": "ALLOCATE_CATEGORY_I", "pibo_id": "P1", "fy_start_year": 2027,
                        "fy_number": 2, "on_date": "2027-05-01"}
        allocation_ii = {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P1", "fy_start_year": 2027,
                         "fy_number": 2, "on_date": "2027-05-01"}
        results = run(commands[:5] + quantities + commands[5:] + [snapshot, allocation_i, allocation_ii, reconcile()])
        self.assertFalse(any("error" in item for item in results), results)
        report = results[-1]
        self.assertEqual(report["review_status"], "MATCHES_RECORDED_DATA")
        self.assertEqual(report["certificates"][0]["source_categories"], ["I"])
        self.assertEqual(report["certificates"][0]["snapshot_tonnes"], "10.000")
        self.assertEqual(report["certificates"][0]["applied_tonnes"], "10.000")
        self.assertEqual({item["destination_category"] for item in report["certificates"][0]["applications"]}, {"I", "II"})
        self.assertEqual([item["recorded_carried_tonnes"] for item in report["cap_checks"]], ["6.000", "4.000"])

    def test_empty_unallocated_and_invalid_requests(self):
        commands = example()
        results = run(commands[:1] + [reconcile(), reconcile(True),
                                     {"command": "RECONCILE_CARRY_FORWARD", "pibo_id": "UNKNOWN", "fy_start_year": 2027}])
        self.assertEqual(results[1]["review_status"], "NO_ALLOCATIONS")
        self.assertIn("supported year", results[2]["error"])
        self.assertIn("not registered", results[3]["error"])
        self.assertEqual(run(commands[:11] + [reconcile(2026)])[-1]["review_status"], "NO_CARRIED_APPLICATIONS")

    def test_reconciliation_flags_inconsistent_internal_carry_totals_and_cap(self):
        entry = {"certificate_id": "C", "source_category": "II", "purpose": "RECYCLING",
                 "tonnes": "5.000", "carried_forward": True, "applied_on": "2027-05-01"}
        state = {"target": Decimal("50"), "carried_applied": Decimal("6"), "applications": [entry]}
        states = {("P1", 2027, "II"): state}
        result = reconcile_carry_forward("P1", 2027, states, {})
        self.assertEqual(result["cap_checks"][0]["status"], "CARRY_TOTAL_MISMATCH")
        entry["tonnes"] = "6.000"
        result = reconcile_carry_forward("P1", 2027, states, {})
        self.assertEqual(result["cap_checks"][0]["status"], "OVER_PROVISIONAL_CAP")

    def test_reconciliation_flags_snapshot_overuse_and_expiry(self):
        entry = {"certificate_id": "C", "source_category": "II", "purpose": "RECYCLING",
                 "tonnes": "5.000", "carried_forward": True, "applied_on": "2027-05-01"}
        state = {"target": Decimal("50"), "carried_applied": Decimal("5"), "applications": [entry]}
        snapshot = {"certificate_id": "C", "unused_valid_tonnes": "2.000", "expiry_date": "2028-04-01"}
        history = SimpleNamespace(records={2026: {"unused_inventory_status": "CAPTURED_PROVISIONAL",
                         "unused_inventory_date": "2027-03-31", "unused_certificates": [snapshot]}})
        states, histories = {("P1", 2027, "II"): state}, {("P1", "II"): history}
        result = reconcile_carry_forward("P1", 2027, states, histories)
        self.assertEqual(result["certificates"][0]["status"], "EXCEEDS_SNAPSHOT_BALANCE")
        snapshot["unused_valid_tonnes"] = "10.000"
        snapshot["expiry_date"] = "2027-04-01"
        result = reconcile_carry_forward("P1", 2027, states, histories)
        self.assertEqual(result["certificates"][0]["status"], "EXPIRED_AT_APPLICATION")

    def test_conflicting_source_categories_are_flagged_without_mutating_log(self):
        first = {"certificate_id": "C", "source_category": "I", "purpose": "RECYCLING",
                 "tonnes": "1.000", "carried_forward": True, "applied_on": "2027-05-01"}
        second = {**first, "source_category": "II"}
        states = {("P1", 2027, "I"): {"recycling_target": Decimal("50"), "carried_applied": Decimal("1"),
                                      "applications": [first]},
                  ("P1", 2027, "II"): {"target": Decimal("50"), "carried_applied": Decimal("1"),
                                       "applications": [second]}}
        result = reconcile_carry_forward("P1", 2027, states, {})
        self.assertEqual(result["review_status"], "REVIEW_REQUIRED")
        self.assertEqual(result["certificates"][0]["status"], "INCONSISTENT_SOURCE_CATEGORY")
        result["certificates"][0]["applications"][0]["tonnes"] = "999"
        self.assertEqual(first["tonnes"], "1.000")


if __name__ == "__main__":
    unittest.main()

"""Check provisional year-end unused certificate snapshots."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def example():
    return [json.loads(line) for line in (ROOT / "examples" / "unused_inventory.jsonl").read_text(encoding="utf-8").splitlines()]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


class UnusedInventoryTests(unittest.TestCase):
    def test_snapshot_remains_fixed_after_next_year_allocation(self):
        results = run(example())
        self.assertFalse(any("error" in item for item in results), results)
        closed, inventory, later, historical = results[10:14]
        self.assertEqual(closed["unused_inventory_status"], "NOT_CAPTURED")
        self.assertIsNone(closed["unused_valid_tonnes_total"])
        self.assertEqual(inventory["unused_valid_tonnes_total"], "10.000")
        self.assertEqual(inventory["unused_certificates"][0]["certificate_id"], "C1")
        self.assertEqual(inventory["carry_forward_surplus_status"], "NOT_IMPLEMENTED")
        self.assertEqual(later["carry_forward_applied"], "5.000")
        self.assertEqual(historical["unused_valid_tonnes_total"], "10.000")
        self.assertEqual(results[14]["unused_valid_tonnes"], "5.000")

    def test_zero_inventory_is_distinct_from_no_snapshot(self):
        commands = example()
        commands[6]["tonnes"] = "40"
        results = run(commands[:12])
        self.assertEqual(results[10]["unused_inventory_status"], "NOT_CAPTURED")
        self.assertEqual(results[11]["unused_inventory_status"], "CAPTURED_PROVISIONAL")
        self.assertEqual(results[11]["unused_valid_tonnes_total"], "0.000")
        self.assertEqual(results[11]["unused_certificates"], [])

    def test_snapshot_requires_closed_year_and_exact_year_end(self):
        commands = example()
        early = dict(commands[11], on_date="2027-03-30")
        results = run(commands[:10] + [commands[11], commands[10], early])
        self.assertIn("No closed", results[10]["error"])
        self.assertIn("31 March", results[12]["error"])

    def test_later_pibo_allocation_prevents_recapture(self):
        commands = example()
        results = run(commands[:13] + [commands[11], commands[13]])
        self.assertIn("later PIBO", results[13]["error"])
        self.assertEqual(results[14]["unused_valid_tonnes_total"], "10.000")

    def test_later_certificate_event_prevents_reconstruction(self):
        commands = example()
        later = [
            {"command": "ISSUE_CERTIFICATE", "id": "FUTURE", "processor_id": "R1", "category": "II",
             "tonnes": "1", "type": "RECYCLING", "rc_flag": False, "generation_date": "2027-04-01"},
            {"command": "LIST_CERTIFICATE", "certificate_id": "FUTURE", "on_date": "2027-04-01"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "FUTURE", "buyer_id": "P1",
             "on_date": "2027-04-01", "trade_value": "1"},
        ]
        results = run(commands[:11] + later + [commands[11], commands[13]])
        self.assertIn("later certificate event", results[14]["error"])
        self.assertEqual(results[15]["unused_inventory_status"], "NOT_CAPTURED")

    def test_inventory_excludes_other_owners_and_categories(self):
        commands = example()
        extra = [
            {"command": "REGISTER_PIBO", "id": "P2", "name": "Other", "type": "Producer"},
            {"command": "ISSUE_CERTIFICATE", "id": "OTHER-OWNER", "processor_id": "R1", "category": "II",
             "tonnes": "10", "type": "RECYCLING", "rc_flag": False, "generation_date": "2026-05-01"},
            {"command": "LIST_CERTIFICATE", "certificate_id": "OTHER-OWNER", "on_date": "2026-05-02"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "OTHER-OWNER", "buyer_id": "P2",
             "on_date": "2026-05-03", "trade_value": "10000"},
            {"command": "ISSUE_CERTIFICATE", "id": "OTHER-CATEGORY", "processor_id": "R1", "category": "III",
             "tonnes": "10", "type": "RECYCLING", "rc_flag": False, "generation_date": "2026-05-01"},
            {"command": "LIST_CERTIFICATE", "certificate_id": "OTHER-CATEGORY", "on_date": "2026-05-02"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "OTHER-CATEGORY", "buyer_id": "P1",
             "on_date": "2026-05-03", "trade_value": "10000"},
        ]
        results = run(commands[:9] + extra + commands[9:12])
        self.assertFalse(any("error" in item for item in results), results)
        inventory = results[-1]
        self.assertEqual(inventory["unused_valid_tonnes_total"], "10.000")
        self.assertEqual([item["certificate_id"] for item in inventory["unused_certificates"]], ["C1"])

    def test_repeated_snapshot_is_a_copy_of_processed_data(self):
        commands = example()
        extra = [
            {"command": "ISSUE_CERTIFICATE", "id": "LATE", "processor_id": "R1", "category": "II",
             "tonnes": "10", "type": "RECYCLING", "rc_flag": False, "generation_date": "2026-06-01"},
            {"command": "LIST_CERTIFICATE", "certificate_id": "LATE", "on_date": "2026-06-02"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "LATE", "buyer_id": "P1",
             "on_date": "2026-06-03", "trade_value": "10000"},
        ]
        results = run(commands[:12] + extra + [commands[11]])
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[11]["unused_valid_tonnes_total"], "10.000")
        self.assertEqual(results[-1]["unused_valid_tonnes_total"], "20.000")
        self.assertEqual([item["certificate_id"] for item in results[11]["unused_certificates"]], ["C1"])

    def test_end_of_year_validity_does_not_imply_next_year_eligibility(self):
        commands = example()
        older = [
            {"command": "ISSUE_CERTIFICATE", "id": "OLD", "processor_id": "R1", "category": "II",
             "tonnes": "10", "type": "RECYCLING", "rc_flag": False, "generation_date": "2025-05-01"},
            {"command": "LIST_CERTIFICATE", "certificate_id": "OLD", "on_date": "2025-05-02"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "OLD", "buyer_id": "P1",
             "on_date": "2025-05-03", "trade_value": "10000"},
        ]
        results = run(commands[:6] + older + commands[6:])
        self.assertFalse(any("error" in item for item in results), results)
        inventory = results[14]
        self.assertEqual(inventory["unused_valid_tonnes_total"], "20.000")
        self.assertEqual(inventory["unused_certificates"][0]["certificate_id"], "OLD")
        self.assertEqual(inventory["unused_certificates"][0]["expiry_date"], "2027-04-01")
        self.assertEqual(results[15]["carry_forward_applied"], "5.000")
        self.assertEqual(results[15]["newly_applied"][0]["certificate_id"], "C1")

    def test_category_i_inventory_preserves_rc_metadata(self):
        path = ROOT / "examples" / "category_i_year_end.jsonl"
        commands = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        commands[8]["tonnes"] = "50"
        snapshot = {"command": "SNAPSHOT_UNUSED_CERTIFICATES", "pibo_id": "P1", "category": "I",
                    "fy_start_year": 2026, "on_date": "2027-03-31"}
        results = run(commands[:15] + [snapshot])
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[-1]["unused_valid_tonnes_total"], "10.000")
        self.assertEqual(results[-1]["unused_certificates"][0]["certificate_id"], "PLAIN1")
        self.assertFalse(results[-1]["unused_certificates"][0]["rc_flag"])

    def test_category_iii_inventory_identifies_eol_without_deciding_eligibility(self):
        path = ROOT / "examples" / "category_iii_allocation.jsonl"
        commands = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        history = {"command": "INITIALIZE_RECYCLING_HISTORY", "pibo_id": "P1", "category": "III",
                   "first_fy_start_year": 2026, "previous_shortfall": False, "previous_deferred": False,
                   "earlier_shortfall": False, "earlier_deferred": False}
        close = {"command": "CLOSE_RECYCLING_YEAR", "pibo_id": "P1", "category": "III",
                 "fy_start_year": 2026, "on_date": "2027-03-31", "request_deferral": False}
        snapshot = {"command": "SNAPSHOT_UNUSED_CERTIFICATES", "pibo_id": "P1", "category": "III",
                    "fy_start_year": 2026, "on_date": "2027-03-31"}
        results = run(commands[:1] + [history] + commands[1:] + [close, snapshot])
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[-1]["unused_valid_tonnes_total"], "10.000")
        self.assertEqual(results[-1]["unused_certificates"][0]["certificate_type"], "EOL")
        self.assertEqual(results[-1]["carry_forward_surplus_status"], "NOT_IMPLEMENTED")


if __name__ == "__main__":
    unittest.main()

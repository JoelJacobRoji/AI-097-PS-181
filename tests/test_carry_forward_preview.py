"""Check provisional carry-forward previews against captured inventories."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def example(name="carry_forward_preview.jsonl"):
    return [json.loads(line) for line in (ROOT / "examples" / name).read_text(encoding="utf-8").splitlines()]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


def preview(category="II", fy_number=3):
    return {"command": "PREVIEW_CARRY_FORWARD", "pibo_id": "P1", "category": category,
            "fy_start_year": 2026, "next_fy_number": fy_number}


class CarryForwardPreviewTests(unittest.TestCase):
    def test_preview_uses_snapshot_and_does_not_apply_certificates(self):
        results = run(example())
        self.assertFalse(any("error" in item for item in results), results)
        output = results[12]
        self.assertEqual(output["report_status"], "PROVISIONAL_PREVIEW_ONLY")
        self.assertTrue(output["not_live_availability"])
        self.assertEqual(output["next_recycling_target"], "50.000")
        self.assertEqual(output["carry_forward_limit"], "5.000")
        self.assertEqual(output["snapshot_date_type_compatible_tonnes"], "10.000")
        self.assertEqual(output["max_under_cap_before_other_rules"], "5.000")
        self.assertEqual(results[13]["carry_forward_applied"], "5.000")
        self.assertEqual(results[14]["applied_tonnes"], "45.000")

    def test_expired_at_next_fy_start_is_excluded(self):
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
        output = results[15]
        self.assertEqual(output["certificates"][0]["preview_reason"], "EXPIRED_AT_FY_START")
        self.assertEqual(output["certificates"][0]["unused_valid_tonnes"], "6.000")
        self.assertEqual(output["snapshot_date_type_compatible_tonnes"], "14.000")
        self.assertEqual(output["max_under_cap_before_other_rules"], "5.000")

    def test_snapshot_and_consecutive_fy_number_are_required(self):
        commands = example()
        results = run(commands[:11] + [preview(), commands[11], preview(fy_number=4), preview(fy_number=True)])
        self.assertIn("inventory first", results[11]["error"])
        self.assertIn("follow the source", results[13]["error"])
        self.assertIn("positive whole", results[14]["error"])

    def test_category_ii_eol_is_not_counted_as_type_compatible(self):
        commands = example()
        eol = [
            {"command": "ISSUE_CERTIFICATE", "id": "EOL-II", "processor_id": "R1", "category": "II",
             "tonnes": "10", "type": "EOL", "rc_flag": False, "generation_date": "2026-05-01"},
            {"command": "LIST_CERTIFICATE", "certificate_id": "EOL-II", "on_date": "2026-05-02"},
            {"command": "TRANSFER_CERTIFICATE", "certificate_id": "EOL-II", "buyer_id": "P1",
             "on_date": "2026-05-03", "trade_value": "10000"},
        ]
        results = run(commands[:9] + eol + commands[9:13])
        self.assertFalse(any("error" in item for item in results), results)
        output = results[-1]
        self.assertEqual(output["snapshot_date_type_compatible_tonnes"], "10.000")
        eol_entry = next(item for item in output["certificates"] if item["certificate_id"] == "EOL-II")
        self.assertEqual(eol_entry["preview_reason"], "TYPE_NOT_SUPPORTED")

    def test_category_i_uses_existing_recycling_target_and_shared_cap(self):
        commands = example("category_i_year_end.jsonl")
        commands[8]["tonnes"] = "50"
        snapshot = {"command": "SNAPSHOT_UNUSED_CERTIFICATES", "pibo_id": "P1", "category": "I",
                    "fy_start_year": 2026, "on_date": "2027-03-31"}
        results = run(commands[:15] + [snapshot, preview(category="I", fy_number=2)])
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[-1]["next_recycling_target"], "60.000")
        self.assertEqual(results[-1]["carry_forward_limit"], "6.000")
        self.assertEqual(results[-1]["max_under_cap_before_other_rules"], "6.000")

    def test_preview_is_a_snapshot_even_after_later_allocation(self):
        commands = example()
        results = run(commands + [preview()])
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[-1]["snapshot_date_type_compatible_tonnes"], "10.000")
        self.assertTrue(results[-1]["not_live_availability"])
        self.assertEqual(results[-2]["unused_valid_tonnes"], "5.000")

    def test_category_iii_eol_is_only_a_date_and_type_compatible_upper_bound(self):
        commands = example("category_iii_allocation.jsonl")
        history = {"command": "INITIALIZE_RECYCLING_HISTORY", "pibo_id": "P1", "category": "III",
                   "first_fy_start_year": 2026, "previous_shortfall": False, "previous_deferred": False,
                   "earlier_shortfall": False, "earlier_deferred": False}
        quantity = {"command": "RECORD_QUANTITY", "pibo_id": "P1", "fy_start_year": 2026,
                    "category": "III", "tonnes": "200"}
        close = {"command": "CLOSE_RECYCLING_YEAR", "pibo_id": "P1", "category": "III",
                 "fy_start_year": 2026, "on_date": "2027-03-31", "request_deferral": False}
        snapshot = {"command": "SNAPSHOT_UNUSED_CERTIFICATES", "pibo_id": "P1", "category": "III",
                    "fy_start_year": 2026, "on_date": "2027-03-31"}
        results = run(commands[:1] + [history, quantity] + commands[1:] + [close, snapshot, preview("III", 4)])
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[-1]["next_recycling_target"], "120.000")
        self.assertEqual(results[-1]["carry_forward_limit"], "12.000")
        self.assertEqual(results[-1]["snapshot_date_type_compatible_tonnes"], "10.000")
        self.assertEqual(results[-1]["certificates"][0]["certificate_type"], "EOL")

    def test_empty_snapshot_and_flooring_at_kilogram_precision(self):
        commands = example()
        commands[6]["tonnes"] = "40"
        result = run(commands[:13])[-1]
        self.assertEqual(result["snapshot_date_type_compatible_tonnes"], "0.000")
        self.assertEqual(result["max_under_cap_before_other_rules"], "0.000")

        commands = example()
        for index in (1, 2, 3):
            commands[index]["tonnes"] = "0.003"
        commands[6]["tonnes"] = "1"
        result = run(commands[:13])[-1]
        self.assertEqual(result["next_recycling_target"], "0.002")
        self.assertEqual(result["carry_forward_limit"], "0.000")

    def test_preview_rejects_mismatched_future_fy_number(self):
        commands = example()
        future = dict(commands[13], fy_number=4)
        results = run(commands[:12] + [future, commands[12]])
        self.assertIn("match existing allocations", results[-2]["error"])
        self.assertEqual(results[-1]["next_fy_number"], 3)

    def test_category_i_does_not_invent_missing_current_year_quantity(self):
        commands = example("category_i_year_end.jsonl")
        commands = [command for command in commands[:15]
                    if not (command["command"] == "RECORD_QUANTITY" and command["fy_start_year"] == 2027)]
        snapshot = {"command": "SNAPSHOT_UNUSED_CERTIFICATES", "pibo_id": "P1", "category": "I",
                    "fy_start_year": 2026, "on_date": "2027-03-31"}
        result = run(commands + [snapshot, preview("I", 2)])[-1]
        self.assertIn("Current FY Category I quantity", result["error"])


if __name__ == "__main__":
    unittest.main()

"""Check the partial rule trace for Category I allocations."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def commands_from(name):
    return [json.loads(line) for line in (ROOT / "examples" / name).read_text(encoding="utf-8").splitlines()]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


def report():
    return {"command": "GET_CATEGORY_I_ALLOCATION_REPORT", "pibo_id": "P1", "fy_start_year": 2026}


class CategoryIRuleTraceTests(unittest.TestCase):
    def test_report_traces_matching_order_and_rc_first(self):
        results = run(commands_from("category_i_report.jsonl"))
        self.assertFalse(any("error" in item for item in results), results)
        output = results[-1]
        self.assertEqual(output["rule_ids_status"], "PARTIAL")
        self.assertEqual([item["rule_id"] for item in output["rule_evaluations"]],
                         ["BR-01", "BR-02", "BR-04", "BR-07", "BR-08", "BR-04"])
        self.assertEqual(output["rule_evaluations"][0]["target_base"], "100.000")
        self.assertEqual(output["rule_evaluations"][1]["target"], "50.000")
        self.assertEqual(output["rule_evaluations"][2]["target"], "30.000")
        self.assertEqual(output["rule_evaluations"][-1]["outcome"], "SATISFIED")
        self.assertEqual(output["rc_applied"], "30.000")
        self.assertEqual(output["recycling_applied"], "40.000")

    def test_depleted_rc_is_not_reported_as_skipped_for_recycling(self):
        commands = commands_from("category_i_report.jsonl")
        for command in commands:
            if command.get("id") == "RC1":
                command["tonnes"] = "20"
        results = run(commands)
        self.assertFalse(any("error" in item for item in results), results)
        output = results[-1]
        self.assertEqual(output["rc_shortfall"], "10.000")
        self.assertEqual(output["recycling_applied"], "30.000")
        events = [row["event"] for row in output["rule_evaluations"]]
        self.assertIn("RC_FIRST_PASS", events)
        self.assertNotIn("RC_RECYCLING_SKIPPED", events)

    def test_unmet_rc_and_carried_cap_are_distinct_checks(self):
        commands = commands_from("category_i_carry_forward.jsonl")
        commands = [item for item in commands
                    if item.get("id") not in ("NEW-RC", "PLAIN")
                    and item.get("certificate_id") not in ("NEW-RC", "PLAIN")]
        results = run(commands + [report()])
        self.assertFalse(any("error" in item for item in results), results)
        output = results[-1]
        trace = output["rule_evaluations"]
        self.assertEqual(output["rc_shortfall"], "24.000")
        self.assertEqual(output["recycling_applied"], "0.000")
        self.assertTrue(any(item["event"] == "RC_FIRST_PASS" and item["outcome"] == "UNMET" for item in trace))
        self.assertTrue(any(item["event"] == "RC_RECYCLING_SKIPPED" and item["certificate_id"] == "OLD-RC" for item in trace))
        self.assertTrue(any(item["rule_id"] == "BR-09" and item["purpose"] == "RC"
                            and item["certificate_id"] == "OLD-RC" for item in trace))

    def test_shared_carry_cap_checks_both_purposes(self):
        results = run(commands_from("category_i_carry_forward.jsonl") + [report()])
        trace = results[-1]["rule_evaluations"]
        purposes = [item["purpose"] for item in trace
                    if item["event"] == "CARRY_FORWARD_LIMIT_CHECK" and item["certificate_id"] == "OLD-RC"]
        self.assertEqual(purposes, ["RC", "RECYCLING"])
        self.assertEqual(results[-1]["carry_forward_applied"], "6.000")

    def test_repeated_and_rejected_allocations_preserve_report_snapshots(self):
        commands = commands_from("category_i_report.jsonl")
        repeated = dict(commands[-2], on_date="2026-05-05")
        invalid = dict(commands[-2], on_date="2026-05-03")
        results = run(commands + [repeated, invalid, report()])
        before, after = results[-4], results[-1]
        self.assertIn("date order", results[-2]["error"])
        self.assertEqual(len(before["rule_evaluations"]), 6)
        self.assertEqual(len(after["rule_evaluations"]), 12)
        self.assertEqual(before["applications"], after["applications"])
        self.assertFalse(any(item["on_date"] == "2026-05-03" for item in after["rule_evaluations"]))


if __name__ == "__main__":
    unittest.main()

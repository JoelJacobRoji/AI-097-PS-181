"""Team examples only. Statement queries must never allocate or settle anything."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]
QUERY = dict(command="GET_COMPLIANCE_STATEMENT", pibo_id="P1", fy_start_year=2026, fy_number=2)


def example(name):
    path = ROOT / "examples" / (name + ".jsonl")
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


class StatementTests(unittest.TestCase):
    def test_cli_determinism_and_closed_totals(self):
        args = [sys.executable, "-m", "src.main", "--fail-on-error", "examples/compliance_statement.jsonl"]
        first = subprocess.check_output(args, cwd=ROOT)
        self.assertEqual(first, subprocess.check_output(args, cwd=ROOT))
        result = json.loads(first.splitlines()[-1])
        self.assertEqual(result["closed_totals"]["ec_payable"], "87500")
        self.assertEqual(result["categories"]["I"]["ec_payable"], "50000")
        self.assertEqual(result["categories"]["II"]["ec_payable"], "37500")
        self.assertEqual(result["categories"]["I"]["rc_applied"], "30.000")
        self.assertEqual(result["certificate_rule_ids"]["RC-I"], ["BR-05", "BR-06", "BR-12"])
        self.assertEqual(result["rule_ids"], sorted(set(result["rule_ids"])))
        self.assertNotIn("BR-11", result["rule_ids"])
        self.assertEqual([(row["certificate_id"], row["purpose"], row["tonnes"])
                          for row in result["applications"]], [
            ("RC-I", "RC", "30.000"), ("PLAIN-I", "RECYCLING", "40.000"),
            ("RC-I", "RECYCLING", "10.000"), ("CAT-II", "RECYCLING", "35.000")])

    def test_demo_swapping_allocation_commands_changes_ec(self):
        commands = example("compliance_statement")
        commands[18], commands[19] = commands[19], commands[18]
        result = run(commands)[-1]
        self.assertEqual(result["categories"]["II"]["cross_category_applied"], "4.000")
        self.assertEqual(result["categories"]["I"]["ec_payable"], "70000")
        self.assertEqual(result["categories"]["II"]["ec_payable"], "7500")
        self.assertEqual(result["closed_totals"]["ec_payable"], "77500")

    def test_same_day_command_order_and_read_only_snapshots(self):
        commands = example("compliance_statement")
        alloc_i, alloc_ii = commands[18:20]
        results = run(commands[:18] + [alloc_ii, QUERY, alloc_i, QUERY, QUERY])
        earlier, later, repeated = results[-4], results[-2], results[-1]
        self.assertEqual(earlier["categories"]["I"]["status"], "NO_ALLOCATION")
        self.assertEqual(earlier["categories"]["I"]["recycling_target"], "60.000")
        self.assertTrue(all(row["category"] == "II" for row in earlier["applications"]))
        self.assertEqual(later["applications"][0]["category"], "II")
        self.assertEqual(later["applications"][-1]["category"], "I")
        self.assertEqual(later["closed_totals"], {"categories": []})
        self.assertEqual(later["applications"], repeated["applications"])
        self.assertEqual(len(later["applications"]), len(earlier["applications"]) + 3)

    def test_backfill_reports_two_increments_without_replaying_the_first(self):
        commands = example("partial_backfill")
        index = next(i for i, cmd in enumerate(commands) if cmd["command"] == "BACKFILL_RECYCLING_SHORTFALL")
        commands.insert(index + 1, QUERY)
        results = run(commands + [QUERY])
        before, after = results[index + 1], results[-1]
        self.assertIsNone(before["closed_totals"]["calculated_refunds_unrounded"])
        self.assertEqual(before["categories"]["II"]["remaining_shortfall"], "6.000")
        self.assertEqual(after["closed_totals"]["calculated_refunds_unrounded"], "45000.00")
        self.assertEqual(after["closed_totals"]["ec_paid"], "75000")
        self.assertEqual([r["tonnes"] for r in after["applications"] if r["purpose"] == "BACKFILL"],
                         ["4.000", "6.000"])
        self.assertIn("BR-11", after["rule_ids"])

    def test_deferred_fulfilment_stays_in_original_year(self):
        next_year = dict(QUERY, fy_start_year=2027, fy_number=3)
        old, current = run(example("deferred_fulfilment") + [QUERY, next_year])[-2:]
        self.assertEqual(old["applications"][-1]["purpose"], "DEFERRED_FULFILMENT")
        self.assertEqual(old["categories"]["II"]["deferral_status"], "GRANTED")
        self.assertEqual(old["closed_totals"]["ec_payable"], "0")
        self.assertEqual(current["applications"], [])

    def test_inventory_preview_and_actual_carry_are_distinct(self):
        next_year = dict(QUERY, fy_start_year=2027, fy_number=3)
        old, current = run(example("carry_forward_preview") + [QUERY, next_year])[-2:]
        self.assertEqual(old["categories"]["II"]["carry_out_preview"]["limit"], "5.000")
        self.assertEqual(current["categories"]["II"]["carry_forward_applied"], "5.000")
        self.assertTrue(current["applications"][0]["carried_forward"])

    def test_no_pibo_leak_and_missing_values_are_not_zero(self):
        other = dict(command="REGISTER_PIBO", id="P2", name="Other", type="Producer")
        qty = dict(command="RECORD_QUANTITY", pibo_id="P2", fy_start_year=2025, tonnes="100")
        query = dict(QUERY, pibo_id="P2")
        result = run(example("compliance_statement") + [
            other, dict(qty, category="IV"), dict(qty, category="I"), query])[-1]
        self.assertEqual(result["applications"], [])
        self.assertEqual(result["certificate_rule_ids"], {})
        self.assertEqual(result["categories"]["IV"]["composting_target"], "100.000")
        self.assertEqual(result["categories"]["I"]["recycling_target"], "60.000")
        self.assertNotIn("rc_target", result["categories"]["I"])
        self.assertNotIn("ec_payable", result["categories"]["IV"])
        self.assertEqual(result["categories"]["II"]["status"], "NO_QUANTITY_HISTORY")

    def test_eol_and_cross_category_provenance(self):
        third = run(example("category_iii_allocation") + [dict(QUERY, fy_number=3)])[-1]
        self.assertEqual(third["categories"]["III"]["eol_applied"], "40.000")
        self.assertIn("BR-03", third["rule_ids"])
        second = run(example("cross_category") + [QUERY])[-1]
        self.assertEqual(second["categories"]["II"]["cross_category_applied"], "20.000")
        self.assertEqual(second["applications"][-1]["source_category"], "I")
        self.assertEqual(second["applications"][-1]["category"], "II")

    def test_rejected_queries_do_not_mutate_history(self):
        commands = example("compliance_statement")
        results = run(commands + [dict(QUERY, fy_number=3), dict(QUERY, pibo_id="X"), QUERY])
        self.assertIn("error", results[-3])
        self.assertIn("error", results[-2])
        self.assertEqual(results[-1], dict(results[-4], line=len(results)))

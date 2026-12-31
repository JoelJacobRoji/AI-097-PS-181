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

    def test_paid_historical_eol_trace_and_refund(self):
        commands = example("category_iii_backfill")
        commands[12]["type"] = "EOL"
        results = run(commands + [QUERY])
        self.assertFalse(any("error" in row for row in results), results)
        statement = results[-1]
        self.assertEqual(results[16]["total_applied"], "0.000")
        self.assertEqual(statement["closed_totals"]["calculated_refunds_unrounded"], "75000.00")
        self.assertEqual(statement["applications"][-1]["purpose"], "BACKFILL")
        self.assertEqual(statement["applications"][-1]["tonnes"], "10.000")
        self.assertIn("BR-11", statement["rule_ids"])
        self.assertIn("BR-03", statement["rule_ids"])
        self.assertIn("BR-03", statement["categories"]["III"]["rule_ids"])
        self.assertEqual(results[-2]["rule_evaluations"][-2]["certificate_id"], "C2")

    def test_deferred_historical_eol_trace_without_refund(self):
        commands = example("deferred_fulfilment")
        for cmd in commands:
            if cmd.get("category") == "II":
                cmd["category"] = "III"
            if cmd["command"] == "ALLOCATE_CATEGORY_II":
                cmd["command"] = "ALLOCATE_CATEGORY_III"
        commands[11]["type"] = "EOL"
        results = run(commands + [QUERY])
        self.assertFalse(any("error" in row for row in results), results)
        statement = results[-1]
        self.assertEqual(results[15]["total_applied"], "0.000")
        self.assertEqual(statement["applications"][-1]["purpose"], "DEFERRED_FULFILMENT")
        self.assertIsNone(statement["closed_totals"]["calculated_refunds_unrounded"])
        self.assertEqual(statement["closed_totals"]["ec_payable"], "0")
        self.assertIn("BR-03", statement["rule_ids"])
        self.assertEqual([r["rule_id"] for r in results[-2]["rule_evaluations"][-2:]],
                         ["BR-03", "BR-09"])

    def test_recycling_only_history_has_no_eol_check(self):
        result = run(example("category_iii_backfill") + [QUERY])[-1]
        self.assertNotIn("BR-03", result["rule_ids"])
        self.assertIn("BR-11", result["rule_ids"])

    def test_rejected_eol_plan_then_exact_shared_limit(self):
        commands = example("category_iii_backfill")
        commands[6].update(type="EOL", tonnes="10")
        commands[11]["amount"] = "300000"
        commands[12]["type"] = "EOL"
        request = commands[15]
        balance = dict(command="GET_CERTIFICATE_STATUS", certificate_id="C2", on_date=request["on_date"])
        # Target 40 t. The old 10 t leaves exactly 6 t for later EOL.
        steps = [QUERY, dict(request, tonnes="6.001"), QUERY, balance,
                 dict(request, tonnes="6"), QUERY, dict(request, tonnes="0.001"), QUERY, balance]
        results = run(commands[:15] + steps)
        before, failed, unchanged, unused, accepted, exact, excess, final, status = results[-9:]
        self.assertIn("Insufficient eligible", failed["error"])
        self.assertEqual(unchanged, dict(before, line=unchanged["line"]))
        self.assertEqual(unused["applied_tonnes"], "0.000")
        self.assertEqual(accepted["backfilled_tonnes"], "6.000")
        self.assertIn("Insufficient eligible", excess["error"])
        self.assertEqual(final, dict(exact, line=final["line"]))
        self.assertEqual(status["unused_valid_tonnes"], "4.000")
        self.assertIsNone(final["closed_totals"]["calculated_refunds_unrounded"])
        checks = [row for row in final["categories"]["III"]["rule_evaluations"]
                  if row["event"] == "EOL_LIMIT_CHECK"]
        self.assertEqual([row["certificate_id"] for row in checks], ["C1", "C2"])

    def test_exhausted_cap_is_checked_but_only_recycling_is_consumed(self):
        commands = example("category_iii_backfill")
        commands[6].update(type="EOL", tonnes="16")
        commands[11]["amount"] = "240000"
        commands[12]["type"] = "EOL"
        extra = [
            dict(commands[12], id="C3", type="RECYCLING", tonnes="24", generation_date="2027-04-03"),
            dict(commands[13], certificate_id="C3"),
            dict(commands[14], certificate_id="C3", trade_value="24000"),
        ]
        results = run(commands[:15] + extra + [commands[15], QUERY])
        self.assertFalse(any("error" in row for row in results), results)
        statement = results[-1]
        trace = statement["categories"]["III"]["rule_evaluations"]
        self.assertEqual([r["certificate_id"] for r in trace if r["rule_id"] == "BR-03"],
                         ["C1", "C2"])
        self.assertEqual([r["certificate_id"] for r in statement["applications"]], ["C1", "C3"])
        self.assertEqual(statement["closed_totals"]["calculated_refunds_unrounded"], "180000.00")

    def test_rejected_queries_do_not_mutate_history(self):
        commands = example("compliance_statement")
        results = run(commands + [dict(QUERY, fy_number=3), dict(QUERY, pibo_id="X"), QUERY])
        self.assertIn("error", results[-3])
        self.assertIn("error", results[-2])
        self.assertEqual(results[-1], dict(results[-4], line=len(results)))

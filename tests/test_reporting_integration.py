"""Reporting across the shared certificate model. All examples are team fixtures."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def example(name):
    lines = (ROOT / "examples" / (name + ".jsonl")).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def query(year=2026, number=2):
    return dict(command="GET_COMPLIANCE_STATEMENT", pibo_id="P1",
                fy_start_year=year, fy_number=number)


class IntegratedReportingTests(unittest.TestCase):
    def replay(self, commands):
        lines = [json.dumps(cmd) for cmd in commands]
        results = run_commands(lines)
        self.assertEqual(results, run_commands(lines))
        self.assertFalse([row for row in results if "error" in row])
        return results

    def test_expiry_is_scoped_to_event_year_without_replaying_purchase(self):
        commands = example("certificate_balance")
        old = query(number=1)
        later = query(2028, 3)
        allocation = dict(commands[8], fy_start_year=2028, fy_number=3, on_date="2028-04-01")
        rows = self.replay(commands[:-1] + [old, commands[-1], commands[-1], allocation, later, old])
        before, expired, repeat, attempt, now, after = rows[-6:]
        self.assertEqual(expired["status"], "EXPIRED")
        self.assertEqual(repeat["unused_valid_tonnes"], "10.000")
        self.assertEqual(attempt["newly_applied"], [])
        self.assertEqual(before, dict(after, line=before["line"]))
        self.assertEqual(after["applications"][0]["tonnes"], "30.000")
        self.assertEqual(now["applications"], [])
        self.assertEqual(now["certificate_rule_ids"], {"C1": ["BR-05"]})
        self.assertIn("BR-05", now["rule_ids"])
        self.assertNotIn("BR-12", now["rule_ids"])

    def test_expiry_without_allocation_is_not_a_trade_or_application(self):
        rows = self.replay(example("certificate_balance") + [query(2028, 3)])
        self.assertEqual(rows[-1]["certificate_rule_ids"]["C1"], ["BR-05"])
        self.assertEqual(rows[-1]["applications"], [])

    def test_rc_short_and_iv_estimate_are_outside_closed_totals(self):
        estimate = example("composting_estimate")[-1]
        result = self.replay(example("company_overview") + [estimate, query(number=1)])[-1]
        first, fourth = (result["categories"][cat] for cat in ("I", "IV"))
        self.assertEqual(first["rc_shortfall"], "30.000")
        self.assertEqual(first["year_end_status"], "OPEN_RC_SHORTFALL")
        self.assertEqual(fourth["year_end_status"], "UNRESOLVED")
        self.assertEqual(fourth["composting_target"], "15.000")
        self.assertEqual(result["closed_totals"]["categories"], ["II"])
        for row in (first, fourth):
            self.assertNotIn("ec_payable", row)
            self.assertNotIn("BR-10", row["rule_ids"])

    def test_missing_rc_input_keeps_target_without_assuming_zero(self):
        commands = example("company_overview")[:3]
        first = self.replay(commands + [query()])[-1]["categories"]["I"]
        self.assertEqual(first["recycling_target"], "60.000")
        self.assertNotIn("rc_target", first)
        self.assertEqual(first["year_end_status"], "MISSING_RC_INPUT")
        self.assertNotIn("BR-04", first["rule_ids"])

    def test_snapshot_preview_and_destination_cap_are_separate(self):
        rows = self.replay(example("carry_forward_preview") + [query(), query(2027, 3)])
        source = rows[-2]["categories"]["II"]
        destination = rows[-1]["categories"]["II"]
        self.assertEqual(source["unused_valid_tonnes_total"], "10.000")
        self.assertEqual(source["unused_inventory_date"], "2027-03-31")
        preview = source["carry_out_preview"]
        self.assertEqual(preview["compatible_tonnes"], "10.000")
        self.assertEqual(preview["max_tonnes"], "5.000")
        self.assertEqual(preview["eligibility_status"], "NOT_VERIFIED")
        self.assertEqual(destination["carry_forward_limit"], "5.000")
        self.assertEqual(destination["carry_forward_applied"], "5.000")
        self.assertEqual(rows[-1]["carry_forward_review"]["review_status"], "MATCHES_RECORDED_DATA")
        self.assertEqual(rows[-1]["carry_forward_review"]["eligibility_status"], "NOT_VERIFIED")

    def test_missing_source_snapshot_is_not_proof_of_surplus(self):
        commands = [cmd for cmd in example("carry_forward_reconciliation")
                    if cmd["command"] != "SNAPSHOT_UNUSED_CERTIFICATES"]
        rows = self.replay(commands + [query(), query(2027, 3)])
        self.assertNotIn("carry_out_preview", rows[-2]["categories"]["II"])
        review = rows[-1]["carry_forward_review"]
        self.assertEqual(review["review_status"], "REVIEW_REQUIRED")
        self.assertEqual(review["certificates"][0]["status"], "NO_SOURCE_SNAPSHOT")
        self.assertIsNone(review["certificates"][0]["snapshot_tonnes"])

    def test_historical_eol_totals_distinguish_original_and_later_use(self):
        commands = example("category_iii_backfill")
        commands[12]["type"] = "EOL"
        result = self.replay(commands + [query()])[-1]
        third = result["categories"]["III"]
        self.assertEqual(third["eol_applied"], "0.000")
        self.assertEqual(third["historical_eol_applied"], "10.000")
        self.assertEqual(third["total_eol_applied"], "10.000")
        self.assertIn("BR-03", third["rule_ids"])
        self.assertEqual(result["closed_totals"]["calculated_refunds_unrounded"], "75000.00")

    def test_rejected_trade_can_record_expiry_without_a_second_purchase(self):
        commands = example("certificate_balance")[:-1]
        trade = dict(commands[6], on_date="2028-04-01")
        results = run_commands([json.dumps(cmd) for cmd in commands + [trade, query(2028, 3)]])
        self.assertEqual(results[-2]["rule_id"], "BR-05")
        self.assertEqual(results[-1]["certificate_rule_ids"], {"C1": ["BR-05"]})
        self.assertEqual(results[-1]["applications"], [])

    def test_expiring_stock_is_in_snapshot_but_outside_next_year_preview(self):
        commands = example("carry_forward_preview")
        older = [dict(commands[6], id="OLD", generation_date="2025-05-01", tonnes="10"),
                 dict(commands[7], certificate_id="OLD", on_date="2025-05-02"),
                 dict(commands[8], certificate_id="OLD", on_date="2025-05-03")]
        result = self.replay(commands[:6] + older + commands[6:] + [query()])[-1]
        source = result["categories"]["II"]
        self.assertEqual(source["carry_forward_applied"], "4.000")
        self.assertEqual(source["unused_valid_tonnes_total"], "20.000")
        self.assertEqual(source["carry_out_preview"]["compatible_tonnes"], "14.000")
        self.assertEqual(source["carry_out_preview"]["max_tonnes"], "5.000")
        self.assertEqual([r["certificate_id"] for r in result["applications"]], ["OLD", "C1"])

    def test_refund_status_and_amount_follow_completion_only(self):
        commands = example("partial_backfill")
        index = next(i for i, cmd in enumerate(commands) if cmd["command"] == "BACKFILL_RECYCLING_SHORTFALL")
        commands.insert(index + 1, query())
        results = self.replay(commands + [query(), query()])
        partial = results[index + 1]["categories"]["II"]
        self.assertEqual(partial["refunds_status"], "PENDING_FULL_FULFILMENT")
        self.assertIsNone(partial["refund_due_unrounded"])
        self.assertEqual(results[-1]["categories"]["II"]["refunds_status"], "PROVISIONAL_FULL_ONLY")
        self.assertEqual(results[-1]["closed_totals"]["calculated_refunds_unrounded"], "45000.00")
        self.assertEqual(results[-1], dict(results[-2], line=results[-1]["line"]))

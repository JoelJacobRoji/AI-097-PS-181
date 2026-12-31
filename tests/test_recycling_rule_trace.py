"""Trace successful recycling year-end and back-fulfilment operations."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def example(name):
    return (ROOT / "examples" / name).read_text(encoding="utf-8").splitlines()


class RecyclingRuleTraceTests(unittest.TestCase):
    def test_deferral_and_ec_have_distinct_traces(self):
        results = run_commands(example("recycling_year_end.jsonl"))
        first, second = results[-2], results[-1]
        self.assertEqual(first["rule_evaluations"][-1],
                         {"rule_id": "BR-09", "event": "DEFERRAL_CHECK", "outcome": "GRANTED", "on_date": "2027-03-31"})
        self.assertEqual([entry["rule_id"] for entry in second["rule_evaluations"][-2:]], ["BR-09", "BR-10"])
        self.assertEqual(second["rule_evaluations"][-2]["outcome"], "ALREADY_USED_IN_WINDOW")
        self.assertEqual(second["rule_ids_status"], "PARTIAL")

    def test_successful_backfill_records_refund_rule_once(self):
        results = run_commands(example("recycling_backfill.jsonl"))
        before, paid, after, final = results[10], results[11], results[15], results[-1]
        self.assertEqual([item["rule_id"] for item in before["rule_evaluations"][-2:]], ["BR-09", "BR-10"])
        self.assertEqual(paid["rule_evaluations"], before["rule_evaluations"])
        self.assertEqual(after["rule_evaluations"][-1],
                         {"rule_id": "BR-11", "event": "FULL_BACKFILL_REFUND",
                          "outcome": "CALCULATED", "on_date": "2027-04-04"})
        self.assertEqual(final["rule_evaluations"], after["rule_evaluations"])
        self.assertEqual(len(after["rule_evaluations"]), len(before["rule_evaluations"]) + 1)

    def test_failed_backfill_does_not_record_success(self):
        commands = [json.loads(line) for line in example("recycling_backfill.jsonl")]
        commands[12]["tonnes"] = "9"
        results = run_commands([json.dumps(command) for command in commands])
        self.assertIn("Insufficient", results[15]["error"])
        self.assertNotIn("BR-11", [item["rule_id"] for item in results[-1]["rule_evaluations"]])

    def test_returned_trace_is_a_copy(self):
        from src.certificates.allocation import allocate_category_ii
        from src.compliance.pibo import Pibo
        from src.compliance.year_end import RecyclingYearHistory
        from datetime import date

        pibo = Pibo("P1", "Example", "Producer")
        pibo.record_quantity(2025, "II", "100")
        states = {}
        allocate_category_ii(pibo, {}, 2026, 1, date(2026, 5, 1), states)
        history = RecyclingYearHistory("P1", "II", 2026, False, False, False, False)
        report = history.close_year(pibo, 2026, date(2027, 3, 31), False, states)
        report["rule_evaluations"][0]["rule_id"] = "CHANGED"
        self.assertEqual(history.get_report(2026)["rule_evaluations"][0]["rule_id"], "BR-01")

    def test_allocation_records_eol_and_carry_checks_when_encountered(self):
        for filename, category, expected_rule, certificate_id in (
            ("category_iii_allocation.jsonl", "III", "BR-03", "E1"),
            ("carry_forward.jsonl", "II", "BR-09", "OLD"),
        ):
            with self.subTest(filename=filename):
                commands = example(filename)
                history = {"command": "INITIALIZE_RECYCLING_HISTORY", "pibo_id": "P1", "category": category,
                           "first_fy_start_year": 2026, "previous_shortfall": False, "previous_deferred": False,
                           "earlier_shortfall": False, "earlier_deferred": False}
                close = {"command": "CLOSE_RECYCLING_YEAR", "pibo_id": "P1", "category": category,
                         "fy_start_year": 2026, "on_date": "2027-03-31", "request_deferral": False}
                results = run_commands([commands[0], json.dumps(history), *commands[1:], json.dumps(close)])
                self.assertFalse(any("error" in result for result in results), results)
                trace = results[-1]["rule_evaluations"]
                self.assertTrue(any(item["rule_id"] == expected_rule and item.get("certificate_id") == certificate_id
                                    for item in trace), trace)
                self.assertEqual([item["rule_id"] for item in trace[:4]], ["BR-01", "BR-02", "BR-07", "BR-08"])

    def test_year_end_copies_actual_base_and_target_trace(self):
        results = run_commands(example("recycling_year_end.jsonl"))
        first, second = results[-2:]
        for report, target in ((first, "40.000"), (second, "50.000")):
            with self.subTest(target=target):
                entries = report["rule_evaluations"]
                self.assertEqual(entries[0]["event"], "TARGET_BASE_CALCULATION")
                self.assertEqual(entries[0]["target_base"], "100.000")
                self.assertEqual(entries[1]["event"], "RECYCLING_TARGET_CALCULATION")
                self.assertEqual(entries[1]["target"], target)

    def test_cross_category_and_repeated_allocation_are_traced_by_call(self):
        commands = example("cross_category.jsonl")
        history = {"command": "INITIALIZE_RECYCLING_HISTORY", "pibo_id": "P1", "category": "II",
                   "first_fy_start_year": 2026, "previous_shortfall": False, "previous_deferred": False,
                   "earlier_shortfall": False, "earlier_deferred": False}
        invalid = {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P1", "fy_start_year": 2026,
                   "fy_number": 2, "on_date": "2026-05-03"}
        close = {"command": "CLOSE_RECYCLING_YEAR", "pibo_id": "P1", "category": "II",
                 "fy_start_year": 2026, "on_date": "2027-03-31", "request_deferral": False}
        results = run_commands([commands[0], json.dumps(history), *commands[1:], json.dumps(invalid), json.dumps(close)])
        self.assertIn("date order", results[-2]["error"])
        trace = results[-1]["rule_evaluations"]
        self.assertEqual(sum(item["event"] == "CATEGORY_FILTER" for item in trace), 2)
        stops = [row for row in trace if row["event"] == "CROSS_CATEGORY_STOP"]
        self.assertEqual(len(stops), 2)
        for row in stops:
            self.assertEqual(row["rule_id"], "BR-07")
            self.assertEqual(row["outcome"], "LIMIT_REACHED")
            self.assertEqual(row["limit"], "20.000")
            self.assertEqual(row["applied"], "20.000")
        self.assertTrue(any(item["event"] == "CROSS_CATEGORY_SELECTION" for item in trace))
        self.assertFalse(any(item["on_date"] == "2026-05-03" for item in trace))


if __name__ == "__main__":
    unittest.main()

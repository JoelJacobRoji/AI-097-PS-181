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
        self.assertEqual(first["rule_evaluations"], [
            {"rule_id": "BR-09", "event": "DEFERRAL_CHECK", "outcome": "GRANTED", "on_date": "2027-03-31"}])
        self.assertEqual([entry["rule_id"] for entry in second["rule_evaluations"]], ["BR-09", "BR-10"])
        self.assertEqual(second["rule_evaluations"][0]["outcome"], "ALREADY_USED_IN_WINDOW")
        self.assertEqual(second["rule_ids_status"], "PARTIAL")

    def test_successful_backfill_records_refund_rule_once(self):
        results = run_commands(example("recycling_backfill.jsonl"))
        before, paid, after, final = results[10], results[11], results[15], results[-1]
        self.assertEqual([item["rule_id"] for item in before["rule_evaluations"]], ["BR-09", "BR-10"])
        self.assertEqual(paid["rule_evaluations"], before["rule_evaluations"])
        self.assertEqual(after["rule_evaluations"][-1],
                         {"rule_id": "BR-11", "event": "FULL_BACKFILL_REFUND",
                          "outcome": "CALCULATED", "on_date": "2027-04-04"})
        self.assertEqual(final["rule_evaluations"], after["rule_evaluations"])
        self.assertEqual(len(before["rule_evaluations"]), 2)

    def test_failed_backfill_does_not_record_success(self):
        commands = [json.loads(line) for line in example("recycling_backfill.jsonl")]
        commands[12]["tonnes"] = "9"
        results = run_commands([json.dumps(command) for command in commands])
        self.assertIn("Insufficient", results[15]["error"])
        self.assertEqual([item["rule_id"] for item in results[-1]["rule_evaluations"]], ["BR-09", "BR-10"])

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
        self.assertEqual(history.get_report(2026)["rule_evaluations"][0]["rule_id"], "BR-09")


if __name__ == "__main__":
    unittest.main()

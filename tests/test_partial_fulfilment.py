"""Test provisional incremental fulfilment of historical shortfalls."""

import json
import unittest
from decimal import Decimal
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]


def example(name):
    return [json.loads(line) for line in (ROOT / "examples" / name).read_text(encoding="utf-8").splitlines()]


def run(commands):
    return run_commands([json.dumps(command) for command in commands])


class PartialFulfilmentTests(unittest.TestCase):
    def test_paid_shortfall_is_completed_across_years_without_early_refund(self):
        results = run(example("partial_backfill.jsonl"))
        self.assertFalse(any("error" in item for item in results), results)
        partial, final = results[14], results[19]
        self.assertEqual((partial["backfilled_tonnes"], partial["remaining_shortfall"]), ("4.000", "6.000"))
        self.assertEqual(partial["refunds_status"], "PENDING_FULL_FULFILMENT")
        self.assertIsNone(partial["refund_due_unrounded"])
        self.assertIsNone(partial["backfill_completed_on"])
        self.assertEqual(results[15]["unused_valid_tonnes"], "0.000")
        self.assertEqual((final["backfilled_tonnes"], final["remaining_shortfall"]), ("10.000", "0"))
        self.assertEqual(results[9]["refunds_status"], "NOT_YET_CALCULATED")
        self.assertEqual(final["refunds_status"], "PROVISIONAL_FULL_ONLY")
        self.assertEqual(final["refund_due_unrounded"], "45000.00")
        self.assertEqual(final["backfill_completed_on"], "2028-04-04")
        self.assertEqual([item["certificate_id"] for item in final["backfill_applications"]], ["C2", "C3"])
        self.assertEqual(results[20]["unused_valid_tonnes"], "0.000")
        self.assertIsNone(partial["refund_due_unrounded"])

    def test_partial_tonnes_cannot_be_reused_for_current_year(self):
        commands = example("partial_backfill.jsonl")
        commands.insert(3, {"command": "RECORD_QUANTITY", "pibo_id": "P1", "fy_start_year": 2026,
                            "category": "II", "tonnes": "100"})
        commands.insert(16, {"command": "ALLOCATE_CATEGORY_II", "pibo_id": "P1", "fy_start_year": 2027,
                             "fy_number": 3, "on_date": "2027-04-04"})
        results = run(commands)
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[16]["total_applied"], "0.000")

    def test_completion_after_three_years_calculates_zero_refund_once(self):
        commands = example("partial_backfill.jsonl")
        for command in commands[16:21]:
            for key in ("generation_date", "on_date"):
                if key in command:
                    command[key] = command[key].replace("2028-", "2030-")
        commands.append(dict(commands[19]))
        results = run(commands)
        self.assertFalse(any("error" in item for item in results[:-1]), results)
        self.assertIsNone(results[14]["refund_due_unrounded"])
        self.assertEqual(results[19]["remaining_shortfall"], "0")
        self.assertEqual(results[19]["backfill_completed_on"], "2030-04-04")
        self.assertEqual(Decimal(results[19]["refund_due_unrounded"]), Decimal("0"))
        self.assertIn("no remaining", results[-1]["error"])

    def test_invalid_or_unavailable_quantity_does_not_change_state(self):
        for tonnes in ("0", "-1", "11", "0.0001", "NaN", None, 0.1, "5"):
            with self.subTest(tonnes=tonnes):
                commands = example("partial_backfill.jsonl")
                commands[14]["tonnes"] = tonnes
                report = {"command": "GET_RECYCLING_YEAR_REPORT", "pibo_id": "P1", "category": "II", "fy_start_year": 2026}
                results = run(commands[:16] + [report])
                self.assertIn("error", results[14])
                self.assertEqual(results[15]["applied_tonnes"], "0.000")
                self.assertEqual(results[16]["remaining_shortfall"], "10.000")
                self.assertEqual(results[16]["backfill_applications"], [])

    def test_existing_full_command_completes_a_partially_fulfilled_shortfall(self):
        commands = example("partial_backfill.jsonl")
        commands[11]["tonnes"] = "10"
        finish = dict(commands[14])
        del finish["tonnes"]
        results = run(commands[:15] + [finish, finish])
        self.assertEqual(results[14]["remaining_shortfall"], "6.000")
        self.assertEqual(results[15]["backfilled_tonnes"], "10.000")
        self.assertEqual(results[15]["refund_due_unrounded"], "56250.00")
        self.assertIn("no remaining", results[16]["error"])

    def test_deferred_shortfall_can_be_fulfilled_in_parts_without_refund(self):
        commands = example("deferred_fulfilment.jsonl")
        commands[14]["tonnes"] = "0.500"
        finish = dict(commands[14])
        del finish["tonnes"]
        results = run(commands[:15] + [finish] + commands[15:])
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual((results[14]["deferred_fulfilled_tonnes"], results[14]["remaining_shortfall"]),
                         ("0.500", "1.500"))
        self.assertEqual(results[14]["rule_evaluations"][-1]["outcome"], "PARTIALLY_FULFILLED")
        self.assertIsNone(results[14]["deferred_fulfilled_on"])
        self.assertEqual(results[15]["deferred_fulfilled_tonnes"], "2.000")
        self.assertEqual(results[15]["remaining_shortfall"], "0")
        self.assertEqual(results[15]["deferred_fulfilled_on"], "2027-05-04")
        self.assertIsNone(results[15]["refund_due_unrounded"])
        self.assertEqual(results[16]["total_applied"], "0.000")

    def test_category_i_paid_shortfall_can_be_fulfilled_in_parts(self):
        commands = example("category_i_year_end.jsonl")
        commands[19]["tonnes"] = "4"
        finish = dict(commands[19])
        del finish["tonnes"]
        results = run(commands[:20] + [finish] + commands[20:])
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[19]["remaining_shortfall"], "6.000")
        self.assertEqual(results[20]["backfilled_tonnes"], "10.000")
        self.assertEqual(results[20]["refund_due_unrounded"], "37500.00")
        self.assertEqual(results[21]["recycling_applied"], "0.000")


if __name__ == "__main__":
    unittest.main()

"""Verify opt-in error behavior without changing the default command flow."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

from src.main import run_commands


ROOT = Path(__file__).resolve().parents[1]
ERROR_EXAMPLE = ROOT / "examples" / "command_error_handling.jsonl"


def run_cli(*arguments):
    result = subprocess.run([sys.executable, "-m", "src.main", *arguments],
                            cwd=ROOT, text=True, capture_output=True)
    return result, [json.loads(line) for line in result.stdout.splitlines()]


class CommandErrorHandlingTests(unittest.TestCase):
    def test_duplicate_fields_cannot_register_the_last_id(self):
        ambiguous = '{"command":"REGISTER_PIBO","id":"P1","id":"P2","name":"A","type":"Producer"}'
        corrected = '{"command":"REGISTER_PIBO","id":"P2","name":"A","type":"Producer"}'
        lines = ["", ambiguous, corrected]
        results = run_commands(lines)
        self.assertEqual(results[0], {"line": 2, "error": "Duplicate field: id"})
        self.assertEqual(results[1]["status"], "registered")
        self.assertEqual(run_commands(lines, stop_on_error=True), results[:1])

    def test_non_json_constants_are_rejected_before_registration(self):
        for token in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(token=token):
                valid = '{"command":"REGISTER_PIBO","id":"P1","name":"A","type":"Producer"}'
                invalid = valid[:-1] + ',"extra":' + token + '}'
                results = run_commands([invalid, valid])
                self.assertEqual(results[0]["error"], "Invalid JSON")
                self.assertEqual(results[1]["status"], "registered")

    def test_invalid_action_is_distinct_from_missing_or_unknown_action(self):
        for action in (None, 1, False, [], {}, "  "):
            with self.subTest(action=action):
                result = run_commands([json.dumps({"command": action})])[0]
                self.assertEqual(result["error"], "Command must be a non-empty string")
        results = run_commands(["{}", '{"command":"OTHER"}'])
        self.assertEqual(results[0]["error"], "Missing field: command")
        self.assertEqual(results[1]["error"], "Unknown command")

    def test_bad_generation_dates_leave_certificate_id_and_capacity_available(self):
        processor = {"command": "REGISTER_PROCESSOR", "id": "R", "name": "A",
                     "annual_capacity": "1"}
        issue = {"command": "ISSUE_CERTIFICATE", "processor_id": "R", "id": "C",
                 "category": "II", "type": "RECYCLING", "rc_flag": False,
                 "tonnes": "1", "generation_date": "2026-05-01"}
        bad = [dict(issue, generation_date=value)
               for value in ("20260501", "2026-W18-5", "2026-02-29", None)]
        results = run_commands([json.dumps(cmd) for cmd in [processor, *bad, issue]])
        for result in results[1:-1]:
            self.assertEqual(result["error"], "Generation date must use YYYY-MM-DD")
        self.assertEqual(results[-1]["valid_tonnes"], "1.000")

    def test_invalid_allocation_date_can_be_corrected_in_same_run(self):
        path = ROOT / "examples" / "category_i_report.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines()
        invalid = dict(json.loads(lines[-2]), on_date="20260504")
        results = run_commands(lines[:-2] + [json.dumps(invalid)] + lines[-2:])
        self.assertEqual(results[-3]["error"], "Allocation date must use YYYY-MM-DD")
        self.assertEqual(results[-2]["newly_applied"][0]["tonnes"], "30.000")
        self.assertEqual(results[-1]["rc_applied"], "30.000")

    def test_default_continues_and_keeps_existing_exit_code(self):
        result, output = run_cli(str(ERROR_EXAMPLE))
        self.assertEqual(result.returncode, 0)
        self.assertEqual([item["line"] for item in output], [1, 3, 4, 5])
        self.assertEqual(output[1]["error"], "Invalid JSON")
        self.assertEqual(output[-1]["pibo_id"], "P2")

    def test_stop_on_error_excludes_later_commands_and_fails(self):
        result, output = run_cli("--stop-on-error", str(ERROR_EXAMPLE))
        self.assertEqual(result.returncode, 1)
        self.assertEqual([item["line"] for item in output], [1, 3])
        self.assertEqual(output[-1]["error"], "Invalid JSON")

    def test_fail_on_error_continues_but_returns_failure(self):
        result, output = run_cli("--fail-on-error", str(ERROR_EXAMPLE))
        self.assertEqual(result.returncode, 1)
        self.assertEqual([item["line"] for item in output], [1, 3, 4, 5])
        self.assertEqual(output[-1]["pibo_id"], "P2")

    def test_successful_file_returns_zero_with_either_flag(self):
        path = str(ROOT / "examples" / "obligations.jsonl")
        for flag in ("--stop-on-error", "--fail-on-error"):
            with self.subTest(flag=flag):
                result, output = run_cli(flag, path)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(output[-1]["recycling"], "66.000")

    def test_programmatic_stop_handles_validation_errors(self):
        lines = ['{"command":"REGISTER_PIBO","id":"P1","name":"Example","type":"Producer"}',
                 '{"command":"REGISTER_PIBO","id":"P1","name":"Duplicate","type":"Producer"}',
                 '{"command":"REGISTER_PIBO","id":"P2","name":"Later","type":"Producer"}']
        stopped = run_commands(lines, stop_on_error=True)
        self.assertEqual(len(stopped), 2)
        self.assertIn("already registered", stopped[-1]["error"])
        self.assertEqual(len(run_commands(lines)), 3)

    def test_large_recorded_quantities_can_close_year_without_decimal_crash(self):
        path = ROOT / "examples" / "recycling_year_end.jsonl"
        commands = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()][:11]
        for command in commands:
            if command["command"] == "RECORD_QUANTITY":
                command["tonnes"] = "9999999999999999999999999.999"
        commands[-1]["request_deferral"] = False
        commands.append({"command": "GET_RECYCLING_YEAR_REPORT", "pibo_id": "P1",
                         "category": "II", "fy_start_year": 2026})
        results = run_commands([json.dumps(command) for command in commands])
        self.assertFalse(any("error" in item for item in results), results)
        self.assertEqual(results[-1]["target"], "4000000000000000000000000.000")
        self.assertEqual(results[-1]["shortfall"], "3999999999999999999999962.000")
        self.assertEqual(results[-1]["ec_payable"], "29999999999999999999999715000")

    def test_unrepresentable_trade_value_returns_error_and_allows_correction(self):
        path = ROOT / "examples" / "recycling_year_end.jsonl"
        commands = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()][:9]
        bad_trade = dict(commands[-1], trade_value="1e1000010")
        results = run_commands([json.dumps(command) for command in commands[:-1] + [bad_trade, commands[-1]]])
        self.assertEqual(results[-2]["error"], "Decimal calculation could not be completed")
        self.assertEqual(results[-1]["status"], "TRANSFERRED")

    def test_large_number_error_does_not_record_an_invalid_quantity(self):
        commands = [
            {"command": "REGISTER_PIBO", "id": "P1", "name": "Example", "type": "Producer"},
            {"command": "RECORD_QUANTITY", "pibo_id": "P1", "fy_start_year": 2025,
             "category": "II", "tonnes": "1e30"},
            {"command": "RECORD_QUANTITY", "pibo_id": "P1", "fy_start_year": 2025,
             "category": "II", "tonnes": "100"},
            {"command": "CALCULATE_OBLIGATIONS", "pibo_id": "P1", "fy_start_year": 2026,
             "category": "II", "fy_number": 1},
        ]
        results = run_commands([json.dumps(command) for command in commands])
        self.assertIn("too large", results[1]["error"])
        self.assertEqual(results[2]["status"], "recorded")
        self.assertEqual(results[3]["recycling"], "30.000")


if __name__ == "__main__":
    unittest.main()

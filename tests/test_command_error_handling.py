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


if __name__ == "__main__":
    unittest.main()

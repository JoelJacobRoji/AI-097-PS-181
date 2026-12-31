import json
import subprocess
import sys
import unittest
from pathlib import Path

from src.main import run_commands


class CommandTests(unittest.TestCase):
    def test_example_file_runs_end_to_end(self):
        root = Path(__file__).resolve().parent.parent
        completed = subprocess.run(
            [sys.executable, "-m", "src.main", "examples/obligations.jsonl"],
            cwd=root, text=True, capture_output=True, check=True,
        )
        results = [json.loads(line) for line in completed.stdout.splitlines()]
        self.assertEqual(len(results), 5)
        self.assertEqual(results[-1]["target_base"], "110.000")
        self.assertEqual(results[-1]["recycling"], "66.000")
        self.assertEqual(results[-1]["recycled_content"], "60.000")

    def test_errors_do_not_replace_or_create_records(self):
        lines = [
            '{"command":"REGISTER_PIBO","id":"P1","name":"Original","type":"Producer"}',
            '{"command":"REGISTER_PIBO","id":"P1","name":"Replacement","type":"Producer"}',
            '{"command":"RECORD_QUANTITY","pibo_id":"P2","fy_start_year":2025,"category":"I","tonnes":"1"}',
            'not json',
            '{"command":"RECORD_QUANTITY","pibo_id":"P1"}',
            '{"command":"UNKNOWN"}',
        ]
        results = run_commands(lines)
        self.assertEqual(results[0]["status"], "registered")
        self.assertEqual(results[1]["error"], "PIBO ID is already registered")
        self.assertEqual(results[2]["error"], "PIBO is not registered")
        self.assertEqual(results[3]["error"], "Invalid JSON")
        self.assertEqual(results[4]["error"], "Missing field: fy_start_year")
        self.assertEqual(results[5]["error"], "Unknown command")


if __name__ == "__main__":
    unittest.main()

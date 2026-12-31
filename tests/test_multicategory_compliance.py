"""Test RC-first allocation and EC together across two categories."""

import json
import unittest
from pathlib import Path

from src.main import run_commands


class MulticategoryComplianceTests(unittest.TestCase):
    def test_rc_first_and_certificate_order_affect_recycling_shortfalls(self):
        root = Path(__file__).resolve().parents[1]
        lines = (root / "examples" / "multicategory_compliance.jsonl").read_text(encoding="utf-8").splitlines()
        results = run_commands(lines)
        self.assertFalse(any("error" in item for item in results), results)
        category_i = results[-1]["categories"]["I"]["report"]
        category_ii = results[-1]["categories"]["II"]["report"]
        self.assertEqual((category_i["rc_target"], category_i["rc_applied"]), ("30.000", "30.000"))
        self.assertEqual((category_i["target"], category_i["applied"], category_i["shortfall"]),
                         ("60.000", "50.000", "10.000"))
        self.assertEqual([(entry["certificate_id"], entry["purpose"], entry["tonnes"])
                          for entry in category_i["applications"]],
                         [("RC-I", "RC", "30.000"), ("PLAIN-I", "RECYCLING", "40.000"),
                          ("RC-I", "RECYCLING", "10.000")])
        self.assertEqual(category_i["ec_payable"], "50000")
        self.assertEqual((category_ii["target"], category_ii["applied"], category_ii["shortfall"]),
                         ("40.000", "35.000", "5.000"))
        self.assertEqual(category_ii["ec_payable"], "37500")
        self.assertEqual(category_ii["cross_category_applied"], "0.000")

    def test_extra_rc_tonnes_cover_category_i_recycling_shortfall(self):
        root = Path(__file__).resolve().parents[1]
        lines = (root / "examples" / "multicategory_compliance.jsonl").read_text(encoding="utf-8").splitlines()
        commands = [json.loads(line) for line in lines]
        for command in commands:
            if command.get("command") == "ISSUE_CERTIFICATE" and command.get("id") == "RC-I":
                command["tonnes"] = "50"
        results = run_commands([json.dumps(command) for command in commands])
        self.assertFalse(any("error" in item for item in results), results)
        categories = results[-1]["categories"]
        self.assertEqual(categories["I"]["report"]["shortfall"], "0.000")
        self.assertEqual(categories["I"]["report"]["ec_payable"], "0")
        self.assertEqual(categories["II"]["report"]["shortfall"], "5.000")
        self.assertEqual(categories["II"]["report"]["ec_payable"], "37500")


if __name__ == "__main__":
    unittest.main()

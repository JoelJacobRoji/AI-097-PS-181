"""Check input contracts, certificate error attribution and safe retries."""

import json
import unittest

from src.command_validation import REQUIRED, validate_command
from src.main import run_commands


def run(*commands):
    return run_commands([json.dumps(command) for command in commands])


PIBO = dict(command="REGISTER_PIBO", id="P", name="Test", type="Producer")
PROCESSOR = dict(command="REGISTER_PROCESSOR", id="R", name="Plant", annual_capacity="10")
ISSUE = dict(command="ISSUE_CERTIFICATE", processor_id="R", id="C", category="I",
             tonnes="2", type="RECYCLING", rc_flag=False, generation_date="2026-03-31")
LIST = dict(command="LIST_CERTIFICATE", certificate_id="C", on_date="2026-03-31")
TRADE = dict(LIST, command="TRANSFER_CERTIFICATE", buyer_id="P", trade_value="100")


class CommandContractTests(unittest.TestCase):
    def test_every_command_checks_each_required_field(self):
        values = dict(first_fy_start_year=2025, fy_start_year=2026, fy_number=1,
                      next_fy_number=2, previous_shortfall=False, previous_deferred=False,
                      earlier_shortfall=False, earlier_deferred=False, request_deferral=False,
                      rc_flag=False)
        for action, names in REQUIRED.items():
            fields = {name: values.get(name, "example") for name in names.split()}
            for missing in fields:
                with self.subTest(action=action, missing=missing):
                    command = dict(fields, command=action)
                    del command[missing]
                    with self.assertRaises(KeyError) as caught:
                        validate_command(command)
                    self.assertEqual(caught.exception.args[0], missing)

    def test_bad_flag_does_not_consume_capacity_or_reserve_id(self):
        results = run(PROCESSOR, dict(ISSUE, rc_flag=1), ISSUE)
        self.assertIn("true or false", results[1]["error"])
        self.assertEqual(results[2]["valid_tonnes"], "2.000")

    def test_input_errors_do_not_get_business_rule_ids(self):
        query = dict(command="GET_COMPANY_OVERVIEW", pibo_id="P", fy_start_year=True, fy_number=1)
        rows = run(PIBO, query, dict(PIBO, id=[]), dict(TRADE, buyer_id=""))
        for row in rows[1:3]:
            self.assertIn("error", row)
            self.assertNotIn("rule_id", row)
        self.assertIsNone(rows[3]["rule_id"])
        self.assertEqual(rows[3]["rule_id_status"], "UNRESOLVED")

    def test_expiry_vs_lot_and_repeat_transfer(self):
        expired = run(PIBO, PROCESSOR, ISSUE, LIST, dict(TRADE, on_date="2027-04-01"))
        self.assertEqual(expired[-1]["rule_id"], "BR-05")
        fractional = run(PIBO, PROCESSOR, dict(ISSUE, tonnes="1.5"), LIST, TRADE)
        self.assertEqual(fractional[-1]["rule_id"], "BR-12")
        repeated = run(PIBO, PROCESSOR, ISSUE, TRADE, LIST, LIST, TRADE, TRADE)
        for index in (3, 5, 7):
            self.assertEqual(repeated[index]["rule_id"], "BR-12")
        self.assertEqual(repeated[6]["status"], "TRANSFERRED")

    def test_no_capacity_and_backdated_event(self):
        rows = run(dict(PROCESSOR, annual_capacity="0"), ISSUE, LIST)
        self.assertEqual(rows[-1]["rule_id"], "BR-06")
        rows = run(PROCESSOR, ISSUE, dict(LIST, on_date="2026-03-30"), LIST)
        self.assertEqual(rows[-2]["rule_id"], "BR-05")
        self.assertEqual(rows[-1]["status"], "LISTED")

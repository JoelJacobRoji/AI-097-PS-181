# PIBO records and obligation calculation

This is a provisional in-memory interface for connecting BR-01, BR-02 and BR-04. A PIBO has an ID, name, type and quantities keyed by financial-year start and category. `Pibo.record_quantity(2025, "I", "100")` records 100 tonnes for FY 2025-26. A recorded zero is different from an absent record. Duplicate records are rejected instead of silently overwriting data; update behaviour remains to be agreed.

`calculate_category_obligations(pibo, fy_start_year, fy_number, category)` returns the PIBO ID, FY, category, target base, recycling target, composting target and RC obligation. The year number such as FY1 or FY2 is provided separately because its calendar mapping has not been confirmed. For Category I, a current-FY quantity is required for RC; historical quantities alone are insufficient.

Provisional gap interpretation: average the two immediately previous financial years if both exist; otherwise use the latest available earlier FY quantity. If no prior data exists, raise an error pending organiser clarification. This is an explicit interpretation of incomplete histories, not a confirmed official rule. For Category IV, the existing BR-02 assumption uses the BR-01 base for the 100% composting target; certificate eligibility remains unresolved. Rounding assumptions are documented in the individual rule notes.

The command runner rejects a later quantity record if it would change an existing allocation's target base or obligations. See `quantity_consistency.md` for the scope and correction limitation.

Once a PIBO has a recorded allocation, the command runner also checks FY numbers against its allocations across years. It does not establish the official FY1 calendar mapping or remember calculation-only FY numbers; see `fy_number_consistency.md`.

Records are currently held in memory for a single run. A provisional command runner is available with `python -m src.main examples/obligations.jsonl`. Its input is one JSON object per line; this example uses `REGISTER_PIBO`, `RECORD_QUANTITY` and `CALCULATE_OBLIGATIONS`. Quantities are strings, `fy_start_year` is the first calendar year of the financial year, and `fy_number` is the separately supplied BR-02 year number. It outputs one JSON object per non-empty line; handled errors include the line number. Processing continues by default, with optional error-handling modes described in `command_error_handling.md`. This is team-created example data and syntax, not the official format.

The runner now also supports limited certificate, trade, allocation, EC, refund and rule-trace flows described elsewhere in `docs/`. It does not yet provide file persistence or a full compliance statement. Its error messages and command format are provisional and must be checked against official materials. The model and interfaces may change as the shared project design develops.

Run all tests from the checkout root: `python -m unittest discover -s tests -v`.

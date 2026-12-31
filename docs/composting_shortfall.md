# Provisional Category IV composting shortfall

Run `python -m src.main examples/composting_shortfall.jsonl`. Its data and command format are illustrative.

The example has previous Category IV quantities of 10 and 20 tonnes. The existing provisional target-base interpretation gives a composting target of 15 tonnes. If an external caller says 12 tonnes have already been verified, the arithmetic is 15 − 12 = 3 tonnes of shortfall.

`CALCULATE_COMPOSTING_SHORTFALL` takes `pibo_id`, `fy_start_year`, `fy_number` and `caller_verified_tonnes`. It validates the number and subtracts it from the target. It rejects quantities above the target, negative values and quantities with more than three decimal places. It returns `verification_status: CALLER_ASSERTED_NOT_CHECKED`.

The program does **not** verify the supplied amount, select certificates, consume certificate balances, close the year or determine EC. In particular, the assignment's Category IV composting target and BR-03 EOL certificate restriction need clarification. This calculator must not be mistaken for a completed Category IV compliance decision. The Category IV target-base interpretation is also provisional; see `br02_notes.md`.

A separate estimate can apply the provisional deferral and EC arithmetic to caller-asserted quantities and history. It still does not verify or record compliance; see `composting_estimate.md`.

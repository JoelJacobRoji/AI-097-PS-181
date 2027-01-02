# AI-097-PS-181

Plastic EPR Credit Compliance Engine for Team AI-097, problem statement PS-181. The project uses Python 3.10 or later and is under development.

## Compliance statement and command validation

Run the following from the repository root with Python 3.10 or later.
The engine and tests use the standard library.

~~~text
python -m src.main --fail-on-error examples/compliance_statement.jsonl
python scripts/run_tests.py
~~~

The last JSON line is a read-only statement for one PIBO and FY. The team
example closes I and II with gross EC of INR 50,000 and INR 37,500 respectively.
See the [command guide and decision log](docs/statement_guide.md),
[validation rules](docs/command_error_handling.md) and
[Keerthi's design addendum](output/pdf/Keerthi_Design_Addendum.pdf).
The example and expected amounts are team-created. Exact organiser file
compatibility remains unverified.

Historical Category III fulfilment records BR-03 checks in the original
year's statement. See the [worked example](docs/statement_guide.md#historical-eol-checks)
for the distinction between checking a certificate and using its tonnes.

## Current runnable slice

The JSON Lines runner uses the shared certificate ledger for registration, issuance, trading, allocation and historical fulfilment. GET_COMPLIANCE_STATEMENT returns a provisional report per PIBO and FY. See the [team decision log](docs/compliance_decisions.md) for unsupported cases and the [five-minute demo](docs/demo_outline.md) for a reproducible walkthrough.

From the repository root, run:

```text
python -m src.main examples/obligations.jsonl
```

The example uses a fictional PIBO. For Category I in FY 2026-27, its two prior quantities of 100 and 120 tonnes give a target base of 110.000 tonnes. With FY2's 60% recycling rate, the recycling target is 66.000 tonnes. The current-year quantity of 200 tonnes produces a separate RC obligation of 60.000 tonnes.

The runner also protects existing allocated obligations from later quantity records that would change their target base or targets. The illustrative rejected command is in `examples/quantity_consistency.jsonl`; see `docs/quantity_consistency.md`.

Once a PIBO has an allocation, FY numbers must also advance consistently across its financial years. See `docs/fy_number_consistency.md`; `examples/fy_number_consistency.jsonl` deliberately demonstrates a rejected FY number.

To run the illustrative shortfall example:

```text
python -m src.main examples/recycling_shortfall.jsonl
```

The example supplies 30.000 tonnes as an assumed already-verified applied total; the program does not verify that figure. For the 40.000-tonne Category II recycling target, the resulting recycling shortfall is 10.000 tonnes. See `docs/recycling_shortfall.md` for its limits.

For a Category IV composting shortfall calculated from a caller-asserted quantity, run:

```text
python -m src.main examples/composting_shortfall.jsonl
```

The program does not verify that quantity or determine which certificate proves composting. See `docs/composting_shortfall.md`.

For a provisional Category IV deferral and EC estimate using caller-asserted quantity and history, run:

```text
python -m src.main examples/composting_estimate.jsonl
```

This does not close the year or record a deferral. See `docs/composting_estimate.md`.

To see the processor capacity and certificate date example, run:

```text
python -m src.main examples/processor_certificates.jsonl
```

The FIFO interpretation and command order are provisional. A date-and-capacity check is not a complete certificate eligibility or allocation check; see `docs/processor_certificates.md`.

To see a provisional certificate listing and transfer with buyer fees, run:

```text
python -m src.main examples/certificate_trade.jsonl
```

The original example transfers the whole valid lot. The provisional partial-trade and revocation example is:

```text
python -m src.main --fail-on-error examples/partial_trade_revocation.jsonl
```

See `docs/certificate_trading.md` for split balances, the issuing-processor seller, the one-transfer restriction and revocation limits.

To see the limited Category II recycling allocation flow, run:

```text
python -m src.main examples/category_ii_allocation.jsonl
```

This records certificate IDs and amounts applied, and prevents the same tonnes from being used twice within the run. It handles Category II recycling certificates from the current and immediately previous FY, subject to the carry-forward cap, and the limited Category I-to-II exception; see `docs/category_ii_allocation.md` for scope and provisional assumptions.

To run the cross-category example:

```text
python -m src.main examples/cross_category.jsonl
```

For the limited Category III recycling and EOL allocation flow, run:

```text
python -m src.main examples/category_iii_allocation.jsonl
```

This demonstrates the 40% EOL cap. The cap, rounding and exclusions are described in `docs/category_iii_allocation.md`.

To see previous-FY certificates considered first and limited by the 10% carry-forward cap, run:

```text
python -m src.main examples/carry_forward.jsonl
```

For a provisional snapshot of unused certificate balances at a closed recycling year end, run:

```text
python -m src.main examples/unused_inventory.jsonl
```

Unused at year end does not by itself mean eligible to carry forward; see `docs/unused_inventory.md`.

To preview the next year's cap against a captured inventory, run:

```text
python -m src.main examples/carry_forward_preview.jsonl
```

The preview is not a certificate allocation or a live availability check. See `docs/carry_forward_preview.md`.

To compare recorded next-year carried applications with the earlier snapshot and provisional caps, run:

```text
python -m src.main examples/carry_forward_reconciliation.jsonl
```

The reconciliation is a recorded-data check, not a final eligibility decision. See `docs/carry_forward_reconciliation.md`.

For the limited Category I RC-first allocation flow, run:

```text
python -m src.main examples/category_i_allocation.jsonl
```

It reports RC and recycling shortfalls separately, with the applied certificate IDs and quantities. See `docs/category_i_allocation.md` for scope and provisional assumptions.

For a later snapshot of the existing Category I allocation, including all recorded certificate applications, run:

```text
python -m src.main examples/category_i_report.jsonl
```

This is an allocation report, not a closed-year compliance statement or an EC calculation. It includes a partial rule trace for the Category I allocation. See `docs/category_i_report.md`.

The provisional Category I carry-forward and RC-first example can be run with:

```text
python -m src.main examples/category_i_carry_forward.jsonl
```

To see the provisional Category II recycling year-end and deferral example:

```text
python -m src.main examples/recycling_year_end.jsonl
```

Closing requires prior-year history. EC payable and recorded payments are separate. The year report retains allocations, deferral, EC and historical checks. GET_COMPLIANCE_STATEMENT adds cross-category application order and certificate evidence. See [trace scope](docs/statement_guide.md) and [year-end calculations](docs/recycling_year_end.md).

For a chronological recycling history with recorded EC payments and outstanding amounts, run:

```text
python -m src.main examples/recycling_history.jsonl
```

The history is provisional, and a calculated refund is kept separate from EC outstanding. See `docs/recycling_history.md`.

For limited Category I, II and III payment and full back-fulfilment examples, run:

```text
python -m src.main examples/recycling_backfill.jsonl
python -m src.main examples/category_iii_backfill.jsonl
python -m src.main examples/category_i_year_end.jsonl
```

This records simulated EC payment and calculates an unrounded refund due after a full eligible back-fulfilment. It does not transfer money. The restrictions and unresolved questions are described in `docs/recycling_backfill.md`.

To see provisional partial progress across two financial years, run:

```text
python -m src.main examples/partial_backfill.jsonl
```

The example calculates a refund only when the entire shortfall is fulfilled, using the completion date. This treatment awaits clarification; see `docs/partial_fulfilment.md`.

For the limited full fulfilment of a deferred recycling shortfall, run:

```text
python -m src.main examples/deferred_fulfilment.jsonl
```

This provisional operation does not infer a fulfilment deadline or later penalty; see `docs/deferred_fulfilment.md`.

To inspect a certificate's valid, invalid, applied and unused quantities, run:

```text
python -m src.main examples/certificate_balance.jsonl
```

An unused balance does not by itself establish eligibility. The status also shows a partial trace for capacity, selected date checks and completed trades. See `docs/certificate_balance.md` and `docs/certificate_rule_trace.md` for the fields, trace scope and provisional expiry behaviour.

To view closed Category II and III recycling reports together for one PIBO and year, run:

```text
python -m src.main examples/recycling_summary.jsonl
```

The summary identifies missing closed reports and is not a complete compliance statement. See `docs/recycling_summary.md` for its scope.

To see the available Category I, II, III and IV results together for one PIBO and year, run:

```text
python -m src.main examples/company_overview.jsonl
```

This overview identifies missing or unfinished results and uses the existing provisional Category IV target calculation. It is not a final compliance statement; see `docs/company_overview.md`.

The command runner can optionally stop at the first handled command error or return a failure exit code after processing the file:

```text
python -m src.main --stop-on-error examples/command_error_handling.jsonl
python -m src.main --fail-on-error examples/command_error_handling.jsonl
```

The example intentionally contains an error. These options and the default behavior are described in `docs/command_error_handling.md`.

## Run all tests

From the repository root use `python scripts/run_tests.py -v` (or `py scripts/run_tests.py` on Windows).
The runner discovers the command-engine tests under tests/ and the standalone
certificate tests at the root. Integration and reporting tests are included once.

To run the suites separately or focus on the integration boundaries:

~~~text
python -m unittest discover -s tests -v
python -m unittest test_certificate test_certificate_capacity test_certificate_lifecycle test_certificate_trading test_processor -v
python -m unittest discover -s tests -p test_certificate_integration.py -v
python -m unittest discover -s tests -p test_reporting_integration.py -v
python -m unittest discover -s tests -p test_compliance_statement.py -v
~~~

The command_error_handling, fy_number_consistency and quantity_consistency
examples intentionally contain rejected lines. Run those without --fail-on-error
when demonstrating continuation. The other examples should complete cleanly.

## Current limits

Each run starts empty. Confirmed surplus, revocation authority and effects, retained-lot restrictions, RC-deficit EC, Category IV closure and exact organiser outputs remain open. Only closed categories contribute to financial totals. Partial trading and unused-certificate revocation follow the documented provisional choices. See [certificate integration](docs/jyothika_certificate_integration.md).

The [preliminary audit](docs/compliance_audit.md) records the earlier baseline. See the [current team decisions](docs/compliance_decisions.md) for the integrated scope.

See [PIBO and compliance design](docs/compliance_module_design.md) and the [integrated team design PDF](output/pdf/AI-097-PS-181_Design.pdf).

Edit `docs/design.md` and run `python scripts/render_design.py` with ReportLab installed to regenerate the PDF. The engine itself needs only the standard library. Team review, official file verification and the recorded demo link are still pending. The team-supplied deadline is 16 January 2027. Confirm updates on the original organiser thread.

For the current test coverage and qualifications for the assignment's listed boundary cases, see `docs/mandatory_edge_review.md`.

For an explanatory arithmetic walkthrough and viva practice exercises, see `docs/compliance_viva_guide.md` and run `python -m learning.compliance_walkthrough`. The walkthrough does not verify certificates or payments.

For a worked RC-first and EC example across Categories I and II, see `docs/multicategory_example.md` and run `python -m src.main examples/multicategory_compliance.jsonl`.

# Category II recycling allocation slice

`ALLOCATE_CATEGORY_II` connects a PIBO's Category II recycling target to certificates recorded in the same in-memory command-file run. Run `python -m src.main examples/category_ii_allocation.jsonl` for a fictional example. The command takes `pibo_id`, `fy_start_year`, `fy_number` and `on_date`. The output lists newly applied IDs and tonnes, total applied and the resulting recycling shortfall. A repeated command tracks prior applications instead of counting them twice.

Certificates must be owned by the PIBO, transferred and valid on the allocation date, with valid unused tonnes and type RECYCLING. Category II certificates generated in the current or immediately previous FY are considered; previous-FY usage counts against the 10% carry-forward limit. Eligible Category II certificates are considered first; if they are exhausted and the target remains unfulfilled, Category I recycling certificates from the current or immediately previous FY may contribute up to 10% of the Category II target. Previous-FY Category I tonnes used this way share the Category II carry-forward allowance. Candidates in each phase are ordered by expiry, generation date, RC priority where earlier keys tie, and ID. The program records applied tonnes on each certificate and may partially use a certificate; under the current provisional lifecycle, a partially used certificate is marked APPLIED and its remaining valid tonnes may be used later while eligible. It cannot be transferred again. The original brief's exact partial-application lifecycle still needs clarification.

For the BR-07 exception, RC-flagged Category I certificates are held back unless the PIBO's Category I RC obligation has been calculated and satisfied in the same run; this is a provisional interaction with BR-04. The cross-category limit is rounded down to three decimal places to avoid exceeding the exact 10% cap; official rounding is unconfirmed. Per-PIBO allocation events must be chronological across categories, with FY numbers consistent across categories and advancing with calendar financial years. See `fy_number_consistency.md`.

The 10% carry-forward limit is rounded down to three decimal places to avoid exceeding the exact cap; the official rounding policy remains unconfirmed. A provisional conservative interpretation of BR-07 blocks Category I substitution while a valid unused Category II candidate remains, even if that candidate's carried portion cannot count because the carry-forward cap has been reached. The interaction requires clarification. The current code treats prior-FY generation as carry-forward even if the PIBO acquired the certificate during the current FY; the ownership aspect of surplus needs clarification. Applying Category I certificates to Category II against the destination-category carry cap is provisional.

This limited flow does not use Category II EOL, Category IV or deferral. EC, refunds and revocation are handled outside this allocation step. Rule tracing is partial. The existing issuance, capacity, transfer and lifecycle assumptions remain. Results are not final compliance statements and official formats are pending. Records are held in memory for one command-file run.

The example's FY2 Category II target is 40.000 tonnes. Two certificates were generated on the same date: RC-flagged C2 is applied first for 20.000 tonnes, then C1 for 20.000 tonnes. C1 retains 10.000 valid unused tonnes. The next allocation applies nothing again.

Run `python -m src.main examples/cross_category.jsonl` for a separate BR-07 example. A 200.000-tonne Category II target uses 170.000 tonnes of Category II certificates and 20.000 tonnes of Category I certificates, leaving a 10.000-tonne shortfall. A repeated allocation cannot exceed the 20.000-tonne cross-category cap.

## BR-07 substitution stops

For a 200 t Category II target, the annual substitution limit is 20 t.
Suppose 160 t of Category II and 7 t of Category I are applied. A later
command with 10 t of new Category II and 30 t of new Category I applies
the 10 t first, then only 13 t of Category I. The remaining shortfall is
10 t and the second Category I certificate retains 17 t.

When a shortfall remains, the provisional CROSS_CATEGORY_STOP trace records
CATEGORY_II_REMAINING if unused eligible own-category stock remains under
the conservative carry policy. Otherwise LIMIT_REACHED records the annual
limit and cumulative use if the allowance is exhausted. A repeat command
can record the same restriction again without using more tonnes. A fulfilled
target or a simple lack of Category I supply alone triggers neither event.
The year-end report copies these internal events. Official wording is pending.

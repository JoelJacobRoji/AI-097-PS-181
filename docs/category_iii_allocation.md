# Category III recycling and EOL allocation

`ALLOCATE_CATEGORY_III` applies eligible, transferred Category III recycling and EOL certificates generated in the current or immediately previous FY to the Category III obligation. Previous-FY use counts against a 10% carry-forward cap. The assignment's EOL limit is implemented as at most 40% of the Category III recycling obligation. Both limits apply when a previous-FY EOL certificate is used. The command reports both limits and applied amounts, newly applied certificate IDs and quantities, total applied and recycling shortfall. Application history is retained for the current command-file run so repeating a command cannot reset either allowance or reuse tonnes.

Candidates follow BR-08: expiry, generation date, RC before plain recycling before EOL when earlier keys tie, then ID. An older EOL certificate is considered before a newer recycling certificate. If EOL capacity is exhausted, the remaining EOL quantity is skipped and later eligible recycling certificates can still be used.

Provisional decisions: the 40% cap is calculated from the Category III recycling target, and when it is not exactly representable to three decimal places it is rounded down to avoid exceeding the exact cap. RC-flagged EOL certificates are excluded pending clarification of their meaning. Partial application and certificate lifecycle, FIFO capacity, trading and FY numbering follow the other documented provisional assumptions. Confirm these with the official sample files or organisers.

This slice excludes Category I and IV, cross-category substitution, EC, refunds, revocation and rule-ID reporting. Previous-FY generation is provisionally treated as carry-forward regardless of when the current owner acquired the certificate. It is not a final compliance statement.

Run `python -m src.main examples/category_iii_allocation.jsonl` for a fictional example. At an FY3 target of 100.000 tonnes, same-date recycling is applied first for 60.000 tonnes and EOL is limited to 40.000 tonnes.

## BR-03 rejection trace and shared cap

Automatic allocation records a provisional EOL_CATEGORY_FILTER event with
outcome REJECTED in rule_evaluations for each otherwise usable own-category
EOL certificate in I or II. The trace lists rejected IDs in ascending order.
The command continues with eligible recycling certificates. Rejection leaves
ownership, status and applied tonnes unchanged. This internal event does not
define an official command error format.

Illustrative example for a 100 t Category III target. Of 15 t carried EOL,
only 10 t counts under the provisional BR-09 cap. Adding 29 t of new EOL
brings usage to 39 t. A later command can use only 1 t of a new 5 t EOL
certificate because the annual limit is 40 t. Plain recycling can supply
the remaining 60 t.

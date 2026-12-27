# Category III recycling and EOL allocation

`ALLOCATE_CATEGORY_III` applies eligible, transferred, current-FY Category III recycling and EOL certificates to the Category III obligation. The assignment's EOL limit is implemented as at most 40% of the Category III recycling obligation. The command reports the EOL limit, EOL tonnes applied, newly applied certificate IDs and quantities, total applied and recycling shortfall. Application history is retained for the current command-file run so repeating a command cannot reset the EOL allowance or reuse tonnes.

Candidates follow BR-08: expiry, generation date, RC before plain recycling before EOL when earlier keys tie, then ID. An older EOL certificate is considered before a newer recycling certificate. If EOL capacity is exhausted, the remaining EOL quantity is skipped and later eligible recycling certificates can still be used.

Provisional decisions: the 40% cap is calculated from the Category III recycling target, and when it is not exactly representable to three decimal places it is rounded down to avoid exceeding the exact cap. RC-flagged EOL certificates are excluded pending clarification of their meaning. Partial application and certificate lifecycle, FIFO capacity, trading and FY numbering follow the other documented provisional assumptions. Confirm these with the official sample files or organisers.

This slice excludes previous-FY certificates and carry-forward, Category I and IV, cross-category substitution, EC, refunds, revocation and rule-ID reporting. It is not a final compliance statement.

Run `python -m src.main examples/category_iii_allocation.jsonl` for a fictional example. At an FY3 target of 100.000 tonnes, same-date recycling is applied first for 60.000 tonnes and EOL is limited to 40.000 tonnes.

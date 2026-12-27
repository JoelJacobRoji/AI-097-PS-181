# Category I RC-first and recycling allocation

`ALLOCATE_CATEGORY_I` connects the separate BR-04 recycled-content (RC) obligation and BR-02 recycling target to certificate records in one command-file run. It reports each target, applied amount and shortfall separately, along with newly applied certificate IDs, purposes and tonnes.

The first pass applies only eligible RC-flagged certificates to the RC obligation. The second pass considers unused eligible recycling tonnes for the recycling target, using BR-08 ordering. RC tonnes are available for recycling only after the RC obligation is satisfied. Applied tonnes are tracked on each certificate, so the same tonnes cannot satisfy both obligations. Repeated allocation commands retain the previous totals.

Only transferred, owned, valid Category I RECYCLING certificates generated in the current or immediately previous FY are considered. Within each pass certificates are ordered by expiry, generation date, RC priority where earlier keys tie, and certificate ID. The RC-first pass takes precedence for the RC obligation even if a plain recycling certificate is older; the plain certificate cannot satisfy the RC obligation. Partial application uses the provisional APPLIED status described in the Category II notes.

BR-09's cap for Category I is provisional: the calculation currently uses 10% of the Category I recycling target as one shared limit for previous-FY tonnes applied to RC and recycling. The cap is rounded down to 0.001 tonnes so it does not exceed the exact value. This target basis and rounding are awaiting clarification. Previous-FY generation is currently treated as carry-forward even if transfer to the current owner occurred during the current FY; how ownership affects the definition of surplus remains unresolved.

This slice does not handle Category I EOL, EC on RC shortfalls, refunds, revocation or rule-ID reporting. The separate Category II flow can use eligible Category I certificates under its 10% exception and tracks their use on the same certificate records. The relationship between RC and EC is awaiting official clarification. FY numbering, capacity and lifecycle assumptions also remain provisional, and results are not final compliance statements.

Run `python -m src.main examples/category_i_allocation.jsonl` for a fictional example. The RC target is 30.000 tonnes and the recycling target is 50.000 tonnes. A 40-tonne RC certificate first contributes 30 tonnes to RC, then its 10-tonne excess contributes to recycling. A 30-tonne plain certificate also contributes to recycling, leaving a 10-tonne recycling shortfall. A repeat command does not apply those tonnes again.

Run `python -m src.main examples/category_i_carry_forward.jsonl` for a provisional carry-forward example. A 60.000-tonne recycling target gives a shared 6.000-tonne cap; the prior-FY RC certificate contributes 6 tonnes to RC before current-FY certificates are applied.

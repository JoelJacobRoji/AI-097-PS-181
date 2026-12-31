# Provisional Category I allocation report

Run `python -m src.main examples/category_i_report.jsonl`. The example data and JSON-lines format are illustrative.

`GET_CATEGORY_I_ALLOCATION_REPORT` reads an existing Category I allocation for a PIBO and financial year. It shows the recycled-content (RC) and recycling targets, applied tonnes and shortfalls separately. It also copies the ordered certificate applications and shows the last Category I allocation date. Run `ALLOCATE_CATEGORY_I` first; a missing allocation is reported as an error, not as zero.

In the example, the RC target is 30 tonnes and the recycling target is 50 tonnes. The 40-tonne RC certificate contributes 30 tonnes to RC and its remaining 10 tonnes to recycling. A separate recycling certificate contributes 30 tonnes to recycling. Thus RC has no shortfall and recycling has a 10-tonne shortfall. The application list identifies the certificate, purpose and quantity for each step.

The report checks that its application records add up to the recorded totals for each purpose. It also contains a partial trace of Category I target calculations and allocation checks for BR-01, BR-02, BR-04, BR-07, BR-08 and BR-09. A check or selection step does not necessarily mean any tonnes were applied; consult the separate application records for that. See `recycling_rule_trace.md` for trace details.

This is a snapshot of Category I allocation, not a closed year or a complete compliance statement. It does not calculate Category I EC, payments or refunds, and its rule trace is incomplete. How an RC shortfall interacts with Category I EC remains unresolved. Applications of Category I certificates to Category II are recorded in the Category II allocation, not in this Category I report. The existing allocation and carry-forward assumptions remain provisional; see `category_i_allocation.md`.

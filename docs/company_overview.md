# Provisional company overview

Run `python -m src.main examples/company_overview.jsonl`. The example and JSON-lines format are illustrative, not official sample data or the final output format.

`GET_COMPANY_OVERVIEW` collects the available results for one PIBO and financial year. It requires `pibo_id`, `fy_start_year` and the separately supplied `fy_number`. The FY number must be consistent with that PIBO's recorded allocations across financial years; see `fy_number_consistency.md`. The mapping of FY1 to calendar years remains unresolved.

The four sections have different levels of support:

- **I:** the closed recycling report when the RC obligation was met and the year was closed; otherwise the allocation snapshot, with separate recycled-content and recycling figures. If allocation has not run, the status is `NO_ALLOCATION`.
- **II and III:** a closed recycling report where one exists. `ALLOCATION_NOT_CLOSED` shows the current allocation target, applications and shortfall without calculating year-end EC. `NO_CLOSED_REPORT` means there is no allocation or closed report for the year. Neither means zero obligation.
- **IV:** if an earlier Category IV quantity exists, the program calculates the provisional composting target from the existing BR-01/BR-02 logic. It marks fulfilment `NOT_IMPLEMENTED`. With no earlier quantity it reports `NO_EARLIER_QUANTITY`, rather than assuming zero. A recorded zero is treated as data.

For example, prior Category IV quantities of 10 and 20 tonnes yield a provisional base and composting target of 15 tonnes. This target uses the current provisional interpretation that Category IV's 100% target is based on the BR-01 base. How Category IV composting is fulfilled, and the relevant certificate type, remain unresolved.

This overview is explicitly `PROVISIONAL_INCOMPLETE`: it is not the required final compliance statement and does not calculate company-wide totals. The sections also represent different moments: open reports show the most recent allocation, closed reports include subsequent payments and back-fulfilment recorded so far, and Category IV's target is calculated from the quantities currently in memory. Requesting the overview does not close a year or apply certificates. Earlier returned results are snapshots.

Category I EC when RC is short, Category IV fulfilment and EC, complete rule IDs, surplus carry-forward and other documented gaps remain outstanding. The output lives only for the current command-file run. See `category_i_year_end.md`, `recycling_year_end.md`, `recycling_backfill.md` and `br02_notes.md` for the underlying assumptions.

# Partial rule trace for allocation and recycling year-end

Run `python -m src.main examples/recycling_year_end.jsonl` to see the trace in Category II reports. The example and its JSON-lines format are provisional.

Run `python -m src.main examples/category_i_report.jsonl` to see a Category I allocation trace. Its report records the BR-07 category filter and BR-08 candidate ordering, as well as:

- `BR-01`, `TARGET_BASE_CALCULATION`: the calculated base for the PIBO, category and FY.
- `BR-02`, `RECYCLING_TARGET_CALCULATION`: the calculated recycling target.
- `BR-04`, `RC_TARGET_CALCULATION`: the Category I recycled-content target, separate from the recycling target.
- `BR-04`, `RC_FIRST_PASS`: RC certificates were considered for recycled content first; the outcome says whether the RC target is satisfied or remains unmet. If an RC certificate is skipped for recycling because RC is still unmet, `RC_RECYCLING_SKIPPED` names the certificate. A skip does not imply that unused tonnes remained on that certificate.
- `BR-09`, `CARRY_FORWARD_LIMIT_CHECK`: the shared provisional carry-forward limit was checked for a previous-FY certificate. The entry names the certificate and whether the check was for RC or recycling.

The Category I allocation report shows its allocation trace. When a supported Category I year is closed, that trace is also copied into the year-end report. It includes repeated checks from repeated allocation commands, and its `rule_ids_status` is `PARTIAL`.

Each successfully closed Category I, II or III recycling year contains `rule_evaluations`. Each entry gives a rule ID, event, outcome and date. Category II and III allocation records these successful operations:

- `BR-01`, `TARGET_BASE_CALCULATION`, and `BR-02`, `RECYCLING_TARGET_CALCULATION`: the base and target used for the successful allocation. These calculations are repeated and traced if allocation is run again.
- `BR-07`, `CATEGORY_FILTER`: allocation performed its own-category certificate selection. `CROSS_CATEGORY_SELECTION` records a Category II attempt to select eligible Category I certificates when the existing exception conditions permit it.
- `BR-08`, `ORDER_OWN_CATEGORY` or `ORDER_CROSS_CATEGORY`: allocation ordered the relevant candidates. Selection and ordering are recorded even when the candidate list is empty; they do not mean a certificate was applied.
- `BR-09`, `CARRY_FORWARD_LIMIT_CHECK`: allocation checked the prior-FY carry-forward limit for a particular certificate. Its ID is included.
- `BR-03`, `EOL_LIMIT_CHECK`: Category III allocation checked the EOL limit for a particular EOL certificate. Its ID is included.

- `BR-09`, `DEFERRAL_CHECK`: the program checked the shortfall deferral conditions. The outcome explains whether deferral was granted, not requested or unavailable. The check runs even if deferral is not requested.
- `BR-09`, `DEFERRED_FULFILMENT`: a supported partial or full fulfilment of a previously deferred recycling shortfall was recorded. Its certificate records appear separately in `deferred_applications`.
- `BR-10`, `EC_CALCULATION`: the program calculated EC when the shortfall was not deferred. The calculated EC can be zero.
- `BR-11`, `FULL_BACKFILL_REFUND`: the supported full back-fulfilment completed and the program calculated an unrounded refund due. Recording a payment alone does not add this entry.
- `BR-11`, `PARTIAL_BACKFILL`: partial progress was recorded without calculating a refund.

For example, a granted deferral records BR-09 but does not calculate EC, so it does not record BR-10. If deferral is not granted, the successful close records both BR-09 and BR-10. A later successful full back-fulfilment adds BR-11 to the report. Failed commands do not add successful-operation entries, and reading a report does not add entries.

An allocation can generate several entries, including repeated rule IDs: a rule can be checked for different certificates or during repeated allocation commands. The trace is a record of checks and completed selection steps, not a claim that every check led to an application. The application list separately records tonnes actually used.

`rule_ids_status` is `PARTIAL`: standalone calculation commands, other rules, rejected operations, back-fulfilment allocation checks and official error IDs are not fully tracked here. These entries describe what the allocation implementation evaluated; they are not yet a complete official list of rules fired, and the official output format remains unknown. The underlying allocation, deferral, refund and certificate assumptions are described in `category_i_allocation.md`, `category_ii_allocation.md`, `category_iii_allocation.md`, `recycling_year_end.md` and `recycling_backfill.md`.

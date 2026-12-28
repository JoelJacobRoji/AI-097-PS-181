# Partial rule trace for recycling year-end

Run `python -m src.main examples/recycling_year_end.jsonl` to see the trace in Category II reports. The example and its JSON-lines format are provisional.

Each successfully closed Category II or III recycling year contains `rule_evaluations`. Each entry gives a rule ID, event, outcome and date. The trace currently records only these successful operations:

- `BR-09`, `DEFERRAL_CHECK`: the program checked the shortfall deferral conditions. The outcome explains whether deferral was granted, not requested or unavailable. The check runs even if deferral is not requested.
- `BR-10`, `EC_CALCULATION`: the program calculated EC when the shortfall was not deferred. The calculated EC can be zero.
- `BR-11`, `FULL_BACKFILL_REFUND`: the supported full back-fulfilment completed and the program calculated an unrounded refund due. Recording a payment alone does not add this entry.

For example, a granted deferral records BR-09 but does not calculate EC, so it does not record BR-10. If deferral is not granted, the successful close records both BR-09 and BR-10. A later successful full back-fulfilment adds BR-11 to the report. Failed commands do not add successful-operation entries, and reading a report does not add entries.

`rule_ids_status` is `PARTIAL`: other rules, rejected operations and official error IDs are not tracked here. These entries describe what this implementation evaluated; they are not yet a complete official list of rules fired, and the official output format remains unknown. The underlying deferral, refund and certificate assumptions are described in `recycling_year_end.md` and `recycling_backfill.md`.

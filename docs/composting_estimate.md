# Provisional Category IV compliance estimate

Run `python -m src.main examples/composting_estimate.jsonl`. The example data and JSON-lines command format are illustrative, not official.

The example's provisional Category IV composting target is 15 tonnes. The caller asserts that 12 tonnes were already verified, leaving a 3-tonne shortfall. With no previous shortfalls and no deferral requested, the estimated EC is 3 × ₹5,000 = ₹15,000.

`ESTIMATE_COMPOSTING_COMPLIANCE` also asks for the deferral request and explicit shortfall/deferral history for the previous two FYs. It uses the same provisional rolling three-FY deferral logic and Category IV EC rate as the recycling year-end calculation. For example, a shortfall of 0.750 tonnes is exactly 5% of a 15-tonne target; if the supplied history allows it and deferral is requested, the estimated EC is zero.

The output labels the supplied quantity and history `CALLER_ASSERTED_NOT_CHECKED`, and labels the whole result `PROVISIONAL_ESTIMATE_ONLY`. The `estimated_deferred` and `estimated_deferral_status` fields are calculations, not a recorded or approved deferral. Calling the command does not close the year, consume certificates, persist history, record a payment or calculate a refund.

The programme cannot yet establish which certificate proves Category IV composting. The Category IV target base, deferral window, and official command/output formats also remain provisional. Therefore the estimate is not a Category IV year-end compliance statement or an official EC assessment. See `composting_shortfall.md`, `br02_notes.md` and `compliance_decisions.md`.

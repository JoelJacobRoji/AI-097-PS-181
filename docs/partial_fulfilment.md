# Provisional partial shortfall fulfilment

Run `python -m src.main examples/partial_backfill.jsonl`. This uses fictional data and a provisional command format.

The example has a 10-tonne Category II shortfall and ₹75,000 recorded as EC paid. A later certificate supplies 4 tonnes, leaving 6 tonnes outstanding. The certificate's 4 tonnes are marked applied and cannot also meet the current year's obligation. At this point the programme records progress but **does not calculate a refund**.

A second certificate supplies the remaining 6 tonnes after the first anniversary but within two years of the original FY end. As a provisional interpretation, the programme uses the date the entire shortfall is fulfilled to choose the refund bracket for the whole EC paid: ₹75,000 × 60% = ₹45,000, unrounded. Whether partial fulfilment should instead receive proportionate refunds, and how dates should be treated, still requires organiser clarification.

## Commands and records

Both `BACKFILL_RECYCLING_SHORTFALL` and `FULFIL_DEFERRED_RECYCLING` accept an optional `tonnes` decimal string with up to three decimal places. A positive value fulfils that amount if enough eligible certificate tonnes exist. Omit `tonnes` to fulfil the entire remaining shortfall, which preserves the previous command behaviour. A zero, negative, over-remaining, invalid or unavailable amount is rejected before certificate balances change.

At year-end, `refunds_status` is `NOT_YET_CALCULATED`; it does not establish that a refund will be due. For a paid shortfall, full EC payment must already be recorded. Until all tonnes are fulfilled, `refund_due_unrounded` and `backfill_completed_on` remain null and `refunds_status` is `PENDING_FULL_FULFILMENT`. On completion the report records the date and a provisional unrounded refund. Repeated completion is rejected. For a deferred shortfall, partial progress is tracked separately and no EC refund is calculated. The original year-end shortfall remains in the historical report.

This supports the same restricted certificate subset as the full flows: same-category, currently valid recycling certificates generated in the FY of fulfilment, plus non-RC Category III EOL within the old obligation's remaining 40% limit. Category I RC and previous-FY certificates remain excluded. Original and partial EOL fulfilment share the old limit. Category I year-end still requires the RC target to be met. Deferred deadlines and penalties, partial-refund treatment, certificate eligibility, rounding and official output remain unresolved. The programme does not transfer money or provide a final compliance statement.

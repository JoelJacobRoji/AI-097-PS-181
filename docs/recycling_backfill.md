# Provisional Category II back-fulfilment

Run `python -m src.main examples/recycling_backfill.jsonl`. The data and JSON-lines commands are illustrative, not official sample data or an official format.

The example closes a Category II year with a 40-tonne target, 30 tonnes applied and a 10-tonne shortfall. The calculated EC payable is 10 × ₹7,500 = ₹75,000. `RECORD_EC_PAYMENT` records that payment in memory; it does not transfer money. A later Category II recycling certificate supplies the full 10 tonnes through `BACKFILL_RECYCLING_SHORTFALL`. The example is inside one year, so the unrounded refund due is ₹75,000 × 75% = ₹56,250. This is a calculation, not a refund payment.

The certificate's applied balance is updated, so those tonnes cannot also satisfy the current year's target. The year-end report retains the original shortfall and original applications, and separately records payments, back-fulfilment applications and the remaining shortfall. Results of previous commands are snapshots.

## Scope and unresolved points

- Only an already-closed Category II recycling shortfall can be back-fulfilled. The complete shortfall and complete EC payment are required. Partial fulfilment, deferred shortfalls, Category III, Category I/RC and Category IV are not implemented in this flow.
- As a conservative provisional limitation, only owned, available Category II recycling certificates generated in the financial year of back-fulfilment are selected. Category I substitution and prior-FY certificates are not supported here. Certificate and PIBO events must be in date order.
- The full payment prerequisite, certificate restrictions and ordering should be reviewed when the organisers clarify BR-11. Exact one-, two- and three-year anniversaries are rejected pending clarification. Refund rounding is also unresolved, so the result is explicitly unrounded.
- An insufficient certificate balance or an unresolved anniversary is rejected before any certificate tonnes change. No official rule-ID errors, persistence, actual payment/refund, or complete final compliance statement are provided.

# Provisional recycling back-fulfilment

Run `python -m src.main examples/recycling_backfill.jsonl`. The data and JSON-lines commands are illustrative, not official sample data or an official format.

The example closes a Category II year with a 40-tonne target, 30 tonnes applied and a 10-tonne shortfall. The calculated EC payable is 10 × ₹7,500 = ₹75,000. `RECORD_EC_PAYMENT` records that payment in memory; it does not transfer money. A later Category II recycling certificate supplies the full 10 tonnes through `BACKFILL_RECYCLING_SHORTFALL`. The example is inside one year, so the unrounded refund due is ₹75,000 × 75% = ₹56,250. This is a calculation, not a refund payment.

The certificate's applied balance is updated, so those tonnes cannot also satisfy the current year's target. The year-end report retains the original shortfall and original applications, and separately records payments, back-fulfilment applications and the remaining shortfall. Results of previous commands are snapshots.

For Category III, run `python -m src.main examples/category_iii_backfill.jsonl`. The same 10-tonne shortfall has an EC rate of ₹10,000 per tonne, so EC payable is ₹100,000. After the full payment is recorded, a later Category III recycling certificate fills the 10 tonnes. The unrounded refund due within one year is ₹100,000 × 75% = ₹75,000.

For Category I, run `python -m src.main examples/category_i_year_end.jsonl`. This flow applies only when RC was fully satisfied before closing the old year. For now, it accepts only non-RC Category I recycling certificates for back-fulfilment; see `category_i_year_end.md`.

## Scope and unresolved points

- Only an already-closed Category I, II or III recycling shortfall can be back-fulfilled. The complete shortfall and complete EC payment are required. Partial fulfilment, deferred shortfalls, RC shortfalls and Category IV are not implemented in this flow.
- As a conservative provisional limitation, only owned, available recycling certificates of the same category generated in the financial year of back-fulfilment are selected. Category III EOL back-fulfilment, Category I substitution and prior-FY certificates are not supported here. EOL treatment for past shortfalls, including how the 40% cap interacts with previous applications, needs clarification. Certificate and PIBO events must be in date order.
- The full payment prerequisite, certificate restrictions and ordering should be reviewed when the organisers clarify BR-11. As a provisional interpretation of "within", the exact one-, two- and three-year anniversaries receive 75%, 60% and 40% respectively. Refund rounding is also unresolved, so the result is explicitly unrounded.
- An insufficient certificate balance is rejected before any certificate tonnes change. No official rule-ID errors, persistence, actual payment/refund, or complete final compliance statement are provided.

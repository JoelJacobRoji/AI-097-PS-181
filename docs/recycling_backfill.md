# Provisional recycling back-fulfilment

Run `python -m src.main examples/recycling_backfill.jsonl`. The data and JSON-lines commands are illustrative, not official sample data or an official format.

The example closes a Category II year with a 40-tonne target, 30 tonnes applied and a 10-tonne shortfall. The calculated EC payable is 10 × ₹7,500 = ₹75,000. `RECORD_EC_PAYMENT` records that payment in memory; it does not transfer money. A later Category II recycling certificate supplies the full 10 tonnes through `BACKFILL_RECYCLING_SHORTFALL`. The example is inside one year, so the unrounded refund due is ₹75,000 × 75% = ₹56,250. This is a calculation, not a refund payment.

The certificate's applied balance is updated, so those tonnes cannot also satisfy the current year's target. The year-end report retains the original shortfall and original applications, and separately records payments, back-fulfilment applications and the remaining shortfall. Results of previous commands are snapshots.

For example, if an eligible certificate has 15 valid tonnes and 10 are used for the old shortfall, only the remaining 5 can be applied to the current target. `test_only_remaining_certificate_balance_can_meet_current_target` checks this across the integrated commands.

For Category III, run `python -m src.main examples/category_iii_backfill.jsonl`. The same 10-tonne shortfall has an EC rate of ₹10,000 per tonne, so EC payable is ₹100,000. After the full payment is recorded, a later Category III recycling certificate fills the 10 tonnes. The unrounded refund due within one year is ₹100,000 × 75% = ₹75,000.

For Category I, run `python -m src.main examples/category_i_year_end.jsonl`. This flow applies only when RC was fully satisfied before closing the old year. For now, it accepts only non-RC Category I recycling certificates for back-fulfilment; see `category_i_year_end.md`.

## Scope and unresolved points

- Only an already-closed Category I, II or III recycling shortfall can be back-fulfilled. Complete EC payment is required. The shortfall can be fulfilled in parts, but no refund is calculated until it is fully fulfilled; see `partial_fulfilment.md`. Deferred shortfalls use a separate flow; RC shortfalls and Category IV are not implemented in this flow.
- The supported certificates are owned, available same-category recycling certificates generated in the financial year of back-fulfilment. Eligible non-RC Category III EOL certificates are also supported under the provisional limit below. Category I substitution and prior-FY certificates are not supported here. Certificate and PIBO events must be in date order.
- Joel chose to allow eligible Category III EOL for the old shortfall within 40% of the old target. EOL tonnes applied at the original year-end and later EOL fulfilments share that limit. For example, if the old target was 40 tonnes and 10 EOL tonnes were already applied, at most 6 additional EOL tonnes can count. This treatment is provisional until organisers clarify the interaction.
- Joel chose to retain the previous-FY exclusion until the BR-09 carry-forward cap's interaction with back-fulfilment is clarified. For example, a certificate generated in FY 2027-28 is excluded from back-fulfilment in FY 2028-29 even if it was generated after the FY 2026-27 shortfall and remains valid. The rejected attempt does not consume its tonnes. This restriction is a provisional limitation, not a statement that the certificate is legally ineligible.
- The full payment prerequisite, partial-refund treatment, certificate restrictions and ordering should be reviewed when the organisers clarify BR-11. As provisional interpretations, the refund bracket is chosen when the whole shortfall is fulfilled and the exact one-, two- and three-year anniversaries receive 75%, 60% and 40% respectively. Refund rounding is unresolved, so the result is explicitly unrounded.
- An insufficient certificate balance is rejected before any certificate tonnes change. No official rule-ID errors, persistence, actual payment/refund, or complete final compliance statement are provided.

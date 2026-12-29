# Provisional recycling history and EC balance

Run `python -m src.main examples/recycling_history.jsonl`. The data and command format are illustrative, not official.

Every closed Category I, II or III recycling report now shows:

- `ec_payable`: EC calculated for the original year-end result.
- `ec_paid`: payments recorded in the current run.
- `ec_outstanding`: EC payable minus recorded payments.
- `payment_status`: `UNPAID`, `PARTIALLY_PAID`, `PAID`, `NO_EC_DUE` or `NO_EC_DUE_DEFERRED`.

In the example, the 2026–27 shortfall is deferred, so it has no EC due at that point. In 2027–28 another deferral is unavailable under the existing provisional rolling-window interpretation, and EC payable is ₹22,500. After a ₹10,000 payment, ₹12,500 remains outstanding; after the next ₹12,500 payment, the status is `PAID`.

`GET_RECYCLING_HISTORY` shows the two prior-year flags supplied when history was initialized, then each closed year in financial-year order. The flags are labelled `CALLER_SUPPLIED`; the programme does not verify historical records from an external source. A history with no closed years has an empty list rather than fabricated results. Each returned history is a snapshot of commands processed so far.

An EC balance and a refund are separate: `ec_outstanding` does not deduct `refund_due_unrounded`. A refund calculation is not proof that a refund was paid, and this programme does not perform payment transactions. `NO_EC_DUE_DEFERRED` does not mean the deferred shortfall itself has been fulfilled; inspect `remaining_shortfall` and the deferred application records.

This is a provisional recycling-only history, not a complete PIBO compliance statement. Category I is supported only when its RC target was met at closing; Category IV, official output, final rule IDs and other documented gaps remain unresolved. Records exist only during one command-file run.

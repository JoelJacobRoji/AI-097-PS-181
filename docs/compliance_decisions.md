# Provisional compliance decision log

These are implementation choices, not organiser confirmations. Review and update them when clarification or official files arrive. This log covers the PIBO and compliance work; the full project decision log must also include the other modules and integration.

| Topic | Current behaviour | Reason and follow-up |
| --- | --- | --- |
| Earlier FY history | Average the immediately preceding two years if both are recorded; otherwise use the latest earlier quantity; reject no history. | The brief does not specify gaps or no history. Confirm both cases. |
| Recorded zero | Count zero as an actual quantity; it is distinct from missing data. | Joel confirmed that zero means no plastic was produced in that FY and must not be ignored. For 0 and 100 tonnes, the base is 50 tonnes. |
| Target rounding and FY1 | Round calculated tonne targets half-up to three decimals; caller supplies the FY number. | The target rounding policy and mapping of FY1 are not specified. |
| Category IV | Calculate the 100% composting target from the current BR-01 base. A supplied verified quantity and prior history are explicitly caller-asserted and not checked; they may be used to estimate deferral and EC. | The target base and acceptable proof of composting need clarification. No Category IV certificate fulfilment, recorded deferral or actual year-end EC is inferred. |
| Carry-forward | Treat prior-FY generated certificate tonnes as carried and apply the provisional cap rounded down to kg precision. An optional snapshot records unused year-end balances without labelling them as eligible surplus. | Whether acquisition date and ownership affect surplus, and the rounding convention, need clarification. A confirmed surplus inventory is not yet implemented. |
| Deferral | Check a rolling three-FY window per category. Support partial or full later fulfilment using a limited set of same-category current-FY recycling certificates. | The exact window, fulfilment deadline, partial fulfilment treatment and eligible certificates need clarification. No deadline or late penalty is invented. |
| Category I EC | Close the recycling year only if RC is fully satisfied; calculate EC on the recycling shortfall. | The brief does not specify how an RC shortfall combines with recycling shortfall for EC. Reject the unresolved case. |
| Paid back-fulfilment | Require the entire EC amount paid; record partial fulfilment, but calculate a refund only after the whole shortfall is fulfilled, using the completion date. Accept only the documented certificate subset. | Partial payment/refund treatment and certificate interactions are unconfirmed. The program does not transfer money. |
| Refund boundaries | Include exact one-, two- and three-year anniversaries in the 75%, 60% and 40% brackets; leave amounts unrounded. | This is a provisional interpretation of "within"; confirm the boundary and refund rounding with the organisers. |
| Late quantity records | Reject a command that would alter an already allocated target base or obligation. | Prevents inconsistent existing allocations; correct the input and rerun, as no correction/rollback workflow exists. |

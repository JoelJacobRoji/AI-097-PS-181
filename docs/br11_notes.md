# BR-11: Environmental compensation refund

When an old shortfall is fulfilled using eligible certificates generated after the shortfall FY, the assignment specifies refunds of 75% within one year, 60% within two years, 40% within three years and 0% after three years. Certificate tonnes used for back-fulfilment cannot also be used for current-year obligations.

`calculate_full_shortfall_refund` calculates the refund for an entire shortfall already confirmed as fulfilled. It takes EC paid as a decimal string or Decimal, the shortfall FY end date and the fulfilment date, both as Python `date` objects. It returns the exact amount without rounding.

The function assumes the caller has verified actual payment, full fulfilment, certificate eligibility and no double counting; it does not perform those checks. The integrated flow can record partial fulfilment, provisionally calculating a refund only when the entire shortfall is met and using the completion date; see `partial_fulfilment.md`. Partial-refund treatment and the refund rounding policy are awaiting clarification. As a provisional interpretation of "within", the exact one-, two- and three-year anniversaries are included in the 75%, 60% and 40% brackets respectively. The following day moves to the next bracket. Revisit these decisions when the organisers answer.

Run tests from the repository root: `python -m unittest discover -s tests -v`.

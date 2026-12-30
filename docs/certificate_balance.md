# Inspecting a certificate balance

Run `python -m src.main examples/certificate_balance.jsonl`. The example data and JSON-lines format are provisional.

`GET_CERTIFICATE_STATUS` shows the certificate's category, owner, type, dates and lifecycle status, along with these quantities:

- `valid_tonnes`: the portion accepted within processor capacity.
- `invalid_tonnes`: the portion rejected by the provisional capacity check.
- `applied_tonnes`: valid tonnes already used for an obligation, including back-fulfilment.
- `unused_valid_tonnes`: valid tonnes minus applied tonnes.

In the example, a 45-tonne certificate crosses the processor's 40-tonne capacity: 40 tonnes are valid and 5 tonnes invalid. After applying 30 valid tonnes, the unused valid balance is 10 tonnes. The invalid 5 tonnes are never included in that balance.

The unused balance is an accounting quantity, not proof that it can be applied or traded. Ownership, category, date, lifecycle, carry-forward limits and other rules must also be checked. `date_and_capacity_valid` checks only generation date, expiry date and a positive valid quantity; it does not perform those other checks or guarantee that any balance is unused.

Under the current provisional lifecycle, a partially applied certificate stays `APPLIED` even after its expiry date. The report can therefore show `APPLIED`, a positive unused balance and `date_and_capacity_valid: false` together. Do not treat that balance as usable after expiry. Lifecycle details and official output format remain subject to clarification.

The status result also includes a partial certificate rule trace covering capacity, selected date checks, expiry transitions and completed transfers. See `certificate_rule_trace.md` for exactly which operations are recorded and how failed operations can discover expiry.

## Allocation across years

The allocator checks ownership, source category, status, generation FY,
event date, date and capacity validity, and remaining valid tonnes in
_eligible_stock. Both own-category use and I-to-II substitution use it.
Historical fulfilment retains its separate, narrower eligibility policy.

Illustrative command tests in tests/test_certificate_balance.py use the
team's provisional capacity and carry rules. With 75 t issued and only
70 t valid, 10 t settles a past shortfall and 50 t covers the current
target. Next FY, the 60 t target permits 6 t carried. Repeating the
allocation uses nothing. At expiry the 4 t balance remains visible but
cannot be used. The 5 t above capacity never entered the usable balance.

In reverse order, 55 valid tonnes less 50 t of current use leaves 5 t.
A full 10 t historical request fails without consuming those 5 t.

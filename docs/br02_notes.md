# BR-02: Category targets

The BR-01 target base is multiplied by the applicable BR-02 recycling rate. Category I starts at 50% and caps at 80%; II starts at 30% and caps at 70%; III starts at 30% and caps at 60%. The rate increases by 10 percentage points per FY. Category IV has no recycling target and has a 100% end-of-life composting target.

`calculate_targets` returns separate `recycling` and `composting` quantities. It accepts a decimal string or Decimal target base, category I, II, III or IV, and a positive FY number. Category I recycled-content obligations belong to BR-04 and are not included here.

Pending clarification: the mapping of FY1 to calendar dates; whether the Category IV 100% target uses the BR-01 base; how composting is fulfilled under BR-03; and rounding targets to three decimals. For now this code uses the supplied base for Category IV and half-up target rounding, clearly as provisional interpretations. It does not decide which certificates can fulfil composting.

Run all tests from the repository root: `python -m unittest discover -s tests -v`.

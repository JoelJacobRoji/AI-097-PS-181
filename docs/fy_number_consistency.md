# Provisional FY-number consistency

Run `python -m src.main examples/fy_number_consistency.jsonl`. The example deliberately contains one rejected command; its data and command format are illustrative.

The assignment gives target percentages for FY1, FY2 and later years, but the calendar year corresponding to FY1 has not been confirmed. The caller therefore still supplies `fy_number`. Once an allocation has been recorded for a PIBO, the programme uses it as a consistency reference for that PIBO:

- The same financial year must use the same FY number across that PIBO's categories.
- Each calendar financial year advances the FY number by one. For example, if FY 2026–27 is supplied as FY2, FY 2027–28 must be FY3 and FY 2029–30 must be FY5.
- This remains true when a target percentage has already reached its cap.

In the example, an allocation for FY 2026–27 is recorded as FY2. A later attempt to allocate FY 2027–28 as FY2 is rejected without applying certificate tonnes. The next command uses FY3 and succeeds.

The check covers allocations, command-runner obligation and shortfall calculations, the composting estimate, the company overview and the carry-forward preview. It does not choose or verify the original FY1 calendar mapping. The reference is per PIBO and exists only for the current command-file run. Calculation-only commands do not create a reference: until an allocation is recorded, the programme cannot check their FY numbers against each other. Direct calls to the standalone calculation functions also have no allocation history.

The per-PIBO reference and input/output format are provisional and must be revisited when the organisers provide the official FY mapping and sample files.

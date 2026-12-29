# BR-01: Target base

For one PIBO and one plastic category, calculate the target base from available previous financial-year quantities. Use the average of the latest two years, or the one available quantity if only one year is available. Keep the result to three decimal places. This is the target base, not the recycling obligation; BR-02 applies the relevant percentage separately.

`calculate_target_base` expects quantities in chronological order, oldest first, as decimal strings or `Decimal` values. The caller is responsible for selecting the previous financial years for the correct PIBO and category. A recorded zero is a valid quantity; a missing year is not represented by zero.

Joel confirmed that a recorded zero means no plastic was produced in that FY and must not be ignored. For example, previous quantities of 0 and 100 tonnes give a target base of 50 tonnes.

## Pending clarification

The assignment does not define a target base when no earlier FY is available. The function currently raises an error rather than inventing a target. The assignment also does not specify a rounding method for a target base halfway between two thousandths of a tonne. The function temporarily uses half-up rounding; revisit it when 10 SECONDS responds. Neither choice is confirmed as an official rule.

Run the tests from the project root with:

```text
python -m unittest discover -s tests -v
```

The team's shared interfaces and official input/output format are not yet confirmed. This module and its interface may need adjustment once the team agrees on the common model and the organisers supply their files.

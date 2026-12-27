# AI-097-PS-181

Plastic EPR Credit Compliance Engine for Team AI-097, problem statement PS-181. The project uses Python 3.10 or later and is under development.

## Current runnable slice

The provisional command runner can register PIBOs, record annual category-wise plastic quantities and calculate obligation targets using BR-01, BR-02 and BR-04. It does not yet implement the full compliance engine. Commands and output are a temporary JSON-lines format, not the official sample format.

From the repository root, run:

```text
python -m src.main examples/obligations.jsonl
```

The example uses a fictional PIBO. For Category I in FY 2026-27, its two prior quantities of 100 and 120 tonnes give a target base of 110.000 tonnes. With FY2's 60% recycling rate, the recycling target is 66.000 tonnes. The current-year quantity of 200 tonnes produces a separate RC obligation of 60.000 tonnes.

Run the tests with:

```text
python -m unittest discover -s tests -v
```

## Current limits

Records live only for the duration of a command-file run. Certificates, trades, allocation, full shortfall and deferral processing, rule-ID reporting and year-end compliance statements are not yet connected. Several rule interpretations, FY numbering, rounding details and the official input/output format remain pending clarification. See `docs/pibo_and_obligations.md` and the rule notes in `docs/`.

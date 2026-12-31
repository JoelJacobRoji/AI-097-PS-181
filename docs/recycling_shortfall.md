# Recycling shortfall from previously verified applications

This provisional calculation connects a BR-02 recycling target to a total amount already applied: recycling shortfall = recycling target - verified applied tonnes. For example, a 40.000-tonne target and 30.000 previously verified applied tonnes give a 10.000-tonne shortfall.

`calculate_recycling_shortfall` accepts a PIBO, FY start, FY number, category I, II or III, and applied tonnes as a decimal string or Decimal. It rejects negative amounts, values beyond three decimal places and amounts above the target. Category I's RC obligation and Category IV's composting obligation are separate; neither shortfall is calculated by this function.

Important: the caller supplies the already-verified applied total. This function and the temporary `CALCULATE_RECYCLING_SHORTFALL` command do not verify certificates, register processors, enforce capacity, trade, expiry, allocation order, cross-category limits, carry-forward caps or prevent double counting. The example input is fictional, and its 30 tonnes are an assumed externally verified total. Do not treat the output as a final compliance statement. A later certificate and allocation flow must supply this figure and enforce the business rules before it can be trusted.

The example command file can be run with `python -m src.main examples/recycling_shortfall.jsonl`. It uses our provisional JSON-lines format; actual command syntax and expected outputs remain pending.

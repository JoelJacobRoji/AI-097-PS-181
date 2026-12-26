# BR-10: Environmental compensation

EC is shortfall tonnes multiplied by the category rate and the history multiplier. The rates per tonne are I: 5,000 rupees, II: 7,500, III: 10,000 and IV: 5,000. Use 1.5 times when the same PIBO and category had a shortfall in the previous FY, or 2 times when there were shortfalls in both previous FYs. Round half-up to a whole rupee per category.

`calculate_environmental_compensation` accepts a shortfall in tonnes as a decimal string or Decimal, a category, and two boolean flags for shortfalls in the previous FY and the FY before that. The caller must provide the correct history for the same PIBO and category. It returns EC as a Decimal number of whole rupees.

This function calculates EC only when the caller has determined the shortfall is subject to compensation. It does not grant or reject BR-09 deferrals; the deferral-history decision is still awaiting clarification. For a no-EC deferral the caller must not charge this computed amount. The effect of recycled-content shortfalls on Category I EC also awaits the organisers' response.

Run tests from the repository root: `python -m unittest discover -s tests -v`.

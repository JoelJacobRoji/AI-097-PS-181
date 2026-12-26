# BR-09: Carry-forward and shortfall limits

Surplus valid certificates roll into the next FY but may count for at most 10% of that FY's category target. `carry_forward_limit` returns that numerical limit; it does not check available certificates, expiry, allocation or actual usage.

A positive shortfall of up to 5% of the target may qualify for a no-EC deferral once per category in any three-FY period. `is_shortfall_within_five_percent` checks only the size of the shortfall. A result of `True` does not mean a deferral is granted: the applicable deferral history and other requirements must also be checked. Zero is not a shortfall.

Both functions accept decimal strings or `Decimal` values. The 10% limit is returned exactly without rounding: a target of 0.001 tonnes yields a mathematical limit of 0.00010 tonnes. How to convert such a limit to usable three-decimal quantities is unresolved and must be agreed before applying it. The functions do not apply certificates or calculate EC.

The organisers have been asked how the three-FY window works and which Category I target is used for the cap and threshold where RC and recycling obligations both exist. Do not assume that a threshold check alone completes BR-09. Revisit this module when the team receives clarification and agrees on shared allocation and historical records.

Run tests from the repository root: `python -m unittest discover -s tests -v`.

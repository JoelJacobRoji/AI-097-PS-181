# BR-04: Category I recycled-content obligation

The recycled-content (RC) obligation is 30% of the quantity of Category I plastic placed on the market in the current financial year. This differs from the BR-01 target base, which uses previous financial years. For example, a current-FY quantity of 200 tonnes gives an RC obligation of 60.000 tonnes.

`calculate_recycled_content_obligation` accepts a current-FY Category I quantity as a decimal string or `Decimal` and returns the obligation to three decimal places. Zero is valid; negative, non-finite and invalid quantities are rejected. Half-up rounding is provisional, pending clarification from 10 SECONDS.

This function only calculates the obligation. Keerthi's allocation module is responsible for applying eligible RC-flagged certificates to it first and allowing only the excess to contribute to the Category I recycling target. The same certificate tonnes must not be counted twice. The treatment of RC shortfalls in EC and shared interfaces also await clarification or team agreement.

Run the tests from the repository root: `python -m unittest discover -s tests -v`.

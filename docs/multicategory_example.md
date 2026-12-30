# RC-first and EC: a worked example

Run `python -m src.main examples/multicategory_compliance.jsonl`. The quantities, certificates, prior-history flags and command format are illustrative.

In FY2 the example PIBO has:

| Obligation | Target |
| --- | ---: |
| Category I recycled content (RC) | 30 tonnes |
| Category I recycling | 60 tonnes |
| Category II recycling | 40 tonnes |

The company has a 40-tonne Category I RC certificate, an older 40-tonne plain Category I recycling certificate and a 35-tonne Category II certificate. The programme applies Category I certificates as follows:

1. Apply 30 tonnes of the RC certificate to RC first. RC is satisfied.
2. Apply the older plain Category I certificate's 40 tonnes to recycling.
3. Apply the RC certificate's remaining 10 tonnes to recycling.

Category I recycling has received 50 tonnes, leaving 10 tonnes unfulfilled. With no previous shortfall and no deferral requested, its EC is 10 × ₹5,000 = ₹50,000. Even though the plain certificate is older, it cannot satisfy RC; the RC-first pass happens before the recycling pass. Within the recycling pass, the older plain certificate is used before the remaining RC tonnes.

The 35-tonne Category II certificate leaves a 5-tonne Category II shortfall. In this example all 80 Category I tonnes have already been used, so none remains for the limited I-to-II exception. With no previous shortfall and no deferral requested, Category II EC is 5 × ₹7,500 = ₹37,500.

The two EC amounts cover only these two recycling obligations, not a complete company-wide statement. Category I year-end is currently supported only when RC is fully met. FY numbering, allocation interactions and other limitations are provisional; see `category_i_year_end.md`, `category_ii_allocation.md` and `compliance_audit.md`.

## Practice modification

In a disposable copy of the example, change the `RC-I` certificate from 40 to 50 tonnes and run the command file again. The extra 10 tonnes remain after RC is met and can satisfy the remaining Category I recycling shortfall. Check that Category I EC becomes zero and explain why Category II is still short. This is practice data, not an official sample.

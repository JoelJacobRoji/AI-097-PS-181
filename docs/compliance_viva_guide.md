# PIBO and compliance: viva practice guide

This guide is for learning the current implementation. It is not a final compliance certificate or confirmation of unanswered assignment rules. Read `compliance_audit.md` and `compliance_decisions.md` alongside it.

## Run a small walkthrough

From the repository root:

```text
python -m learning.compliance_walkthrough
```

The walkthrough uses the existing calculation functions with fictional data. It **assumes** 50 recycling tonnes were already applied; it does not verify certificates, prove the separate RC obligation was met, record EC payment or issue a refund. It illustrates the arithmetic only.

| Step | Example | Result |
| --- | --- | ---: |
| BR-01 base | Previous quantities: 100 and 100 tonnes | 100 tonnes |
| BR-02 recycling | Category I, FY2: 60% of the base | 60 tonnes |
| BR-04 RC | 30% of current-FY Category I quantity of 100 | 30 tonnes |
| Recycling shortfall | Target 60 minus assumed applied 50 | 10 tonnes |
| BR-09 carry limit | 10% of the 60-tonne recycling target | 6 tonnes |
| BR-09 deferral | Requested, but 10 tonnes exceeds 5% of 60 | Not granted |
| BR-10 EC | 10 × ₹5,000 × 1.5, with a previous-year shortfall | ₹75,000 |
| BR-11 refund illustration | If all EC was paid and the shortfall fully fulfilled on the one-year anniversary | ₹56,250 unrounded |

The anniversary is included in the 75% bracket as a **provisional interpretation**. The actual integrated flow must separately check payment, certificate eligibility and fulfilment. The Category I year-end flow currently rejects cases where the RC obligation is unmet.

## Explain the three current choices

1. **Category I RC shortfall:** if the RC target is 30 tonnes and only 20 are applied, the program leaves year-end unresolved and calculates no year-end EC. This also applies if the recycling target is already met. The RC and recycling obligations are separate; the organisers have not clarified how an RC shortfall affects EC.
2. **Category IV:** an estimate based on a caller's asserted composted tonnes is labelled unverified. It does not validate a certificate or close the year, because the evidence that fulfils this target is still unclear.
3. **Refund:** for a paid shortfall of 10 tonnes, if 4 tonnes are fulfilled now and 6 later, the first step records progress without calculating a refund. When the remaining 6 tonnes are fulfilled, one refund is calculated using the completion date. This is Joel's provisional choice, not a confirmed organiser rule.

The year-end restriction is broader than the specific case where both RC and recycling fall short: currently **any** Category I RC shortfall blocks close. Once clarification arrives, review these decisions and their tests before changing them.

## Where to find your logic

| Topic | Code to read | What to explain |
| --- | --- | --- |
| PIBO quantities | `src/compliance/pibo.py`, `src/compliance/records.py` | A recorded zero is data; a missing FY is different. The command runner protects already allocated targets against later changing history. |
| BR-01 | `src/compliance/target_base.py`, `src/compliance/obligations.py` | Use the two relevant previous years, or the documented provisional fallback when history is incomplete. |
| BR-02 | `src/compliance/recycling_targets.py` | Starting percentage, annual increase and cap; FY1's calendar mapping is not confirmed. |
| BR-04 | `src/compliance/recycled_content.py`, `src/certificates/allocation.py` | Calculate RC from current-FY Category I quantity; eligible RC tonnes go to RC first. |
| BR-09 | `src/compliance/carry_forward.py`, `src/compliance/shortfall_decision.py`, `src/compliance/year_end.py` | The 10% limit, 5% test and provisional rolling deferral history are separate checks. |
| BR-10 | `src/compliance/environmental_compensation.py` | Category rate × shortfall × history multiplier; round half-up to a rupee. |
| BR-11 | `src/compliance/refunds.py`, `src/compliance/backfill.py` | Calculate a refund only after the integrated flow's required checks; never use the same tonnes twice. |

Useful Python ideas in these files: `Decimal` keeps decimal calculations explicit; a dictionary stores named values such as rates; `if`/`elif` selects a rule branch; `min` enforces an upper limit; and `date` lets the code compare financial-year boundaries. A function returning a result does not by itself prove that the caller's inputs were verified.

## Practise with the walkthrough

Work in a disposable copy of the walkthrough and predict the result before running it. These are practice changes, not changes to the assignment rules.

1. Change `previous_quantities` to `["100", "120"]`. The base becomes 110 tonnes and the FY2 recycling target becomes 66 tonnes. With the other example values unchanged, the shortfall is 16 tonnes and EC is ₹1,20,000.
2. Keep the original values but change `financial_year_number` to `1`. The recycling target becomes 50 tonnes, the shortfall becomes zero and the walkthrough skips the refund illustration.
3. Keep the original values but change `assumed_recycling_tonnes` to `Decimal("57")`. The 3-tonne shortfall is exactly 5% of 60. The example requests deferral and its supplied history says no previous deferral, so the provisional decision is `GRANTED` and EC is zero.
4. Explain why previous quantities of `0` and `100` give a base of 50 tonnes. A recorded zero means no plastic was produced that year; it is not a missing record.

### Carry-forward and deferral together

Imagine a Category II target of 50 tonnes. The recorded prior-year inventory contains 10 unused tonnes; under the current provisional carry-forward calculation, at most 5 tonnes (10% of 50) can be applied. If another 43 eligible tonnes from the current year are applied, the total is 48 and the shortfall is 2 tonnes. That shortfall is 4% of the target, so if deferral is requested and the recent history permits it, the current code grants deferral and records zero EC for that close. Deferral records an outstanding shortfall; it does not fulfil those 2 tonnes.

The test `test_carry_limit_then_new_certificate_and_deferral_are_consistent` walks through this example. A matching snapshot does not establish that the old tonnes are officially eligible surplus; that interpretation and the deferral rules are still provisional.

For a multi-category example with actual in-memory certificate allocation records, read `multicategory_example.md`. It explains why the RC-first pass and certificate order matter for the recycling shortfall and EC.

## Practise a hypothetical code change

An interviewer could ask: “For this exercise, change the Category II EC rate from ₹7,500 to ₹8,000 per tonne.” In a disposable copy of the checkout, locate the `rates` dictionary in `src/compliance/environmental_compensation.py` and identify the `"II"` entry. Explain how the same shortfall and history multiplier would now use ₹8,000. The existing assignment tests expect ₹7,500, so they should fail until the exercise's expected results are changed. The actual assignment rate remains ₹7,500; do not submit the hypothetical change as a rule change.

Run the relevant existing tests with:

```text
python -m unittest discover -s tests -p test_environmental_compensation.py -v
python -m unittest discover -s tests -p test_refunds.py -v
python -m unittest discover -s tests -p test_year_end.py -v
```

To explain the whole project in the viva, trace a PIBO's inputs to its target, show which certificates were applied, calculate the remaining shortfall, explain the deferral and EC decision, then describe any later fulfilment and refund. Clearly identify the provisional interpretations and the missing official sample output.

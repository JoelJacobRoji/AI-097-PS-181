# Preliminary PIBO and compliance audit

**Historical baseline.** The counts and outstanding tasks below describe the original review. After PR #5 the baseline was 318 engine and 38 root tests. The reporting branch adds ten tests. Run `python scripts/run_tests.py` for both suites. See [statement guide](statement_guide.md) and [team decisions](compliance_decisions.md) for the current implementation.

Reviewed against the original PS-181 assignment on 29 December 2026. This is a preliminary audit of the current Python implementation, not a declaration that the whole assignment or the individual module is complete. The official sample files, expected outputs and organiser answers were not available for this review.

## Audit outcome and priorities

- **Implemented with qualifications:** the PIBO, target, shortfall, recycling year-end, EC, payment and limited fulfilment flows described below run together. The existing implementation uses explicit provisional policies where the brief is unclear.
- **Do not present as final compliance:** Category I year-end remains open whenever RC is short. Category IV provides a caller-asserted estimate only. Neither case produces an actual closed-year EC result.
- **Before submission:** integrate and review all modules; implement the complete per-PIBO/FY statement and all required rule-ID/error reporting; complete missing lifecycle, carry-forward and other flows; validate against the official format and files if received. Update decisions and retest when the organisers answer. The team must prepare the required design PDF, README, decision log and demo link for the 16 January 2027 deadline.
- **Communication correction made during this audit:** a newly closed recycling report now says `refunds_status: NOT_YET_CALCULATED`, rather than `NOT_IMPLEMENTED`. A supported full back-fulfilment can later calculate a provisional refund; the initial label is not a claim that a refund will be payable.

## Verification performed

- `python -m unittest discover -s tests`: 261 team-created tests passed, including the listed edge-case coverage in `mandatory_edge_review.md` and the combined carry-forward/deferral and partial-refund examples.
- `python -m learning.compliance_walkthrough`: the illustrative 60-tonne Category I target, 10-tonne shortfall and 75,000-rupee EC were reproduced. The example assumes applied tonnes and payment rather than verifying them.
- `python -m src.main examples/multicategory_compliance.jsonl`: RC-first applied 30 tonnes to RC before 50 tonnes to Category I recycling; the resulting I and II recycling EC amounts were 50,000 and 37,500 rupees. The output explicitly remains incomplete for the company.

These results provide evidence for the tested scenarios only. They do not validate the official file grammar, expected output, every rule interaction or organiser-specific interpretations.

## Rule-by-rule status

| Area | Current implementation and evidence | Remaining work or qualification |
| --- | --- | --- |
| PIBO and BR-01 | Category-wise quantities and target bases are supported. Tests include one earlier FY and historical-record consistency (`test_obligations.py`, `test_target_base.py`, `test_quantity_consistency.py`). Joel confirmed that a recorded zero is a real year with no production and must be counted. | Empty history is rejected; gaps use a provisional fallback. Rounding is provisional. |
| BR-02 | Recycling rates and caps for I-III and a provisional IV composting target are calculated (`test_recycling_targets.py`). Once a PIBO has an allocation, FY numbers are checked across years and categories (`test_fy_numbering.py`). | FY1's calendar mapping, the per-PIBO reference, Category IV target base and some rounding choices are unconfirmed. Calculation-only commands do not establish an FY reference. |
| BR-04 | The current-FY Category I RC target and RC-first allocation are implemented and tested (`test_recycled_content.py`, `test_category_i_allocation.py`). | The effect of an RC shortfall on EC is unresolved. Category I year-end is rejected if RC is unmet. |
| BR-09 | The numerical limits, provisional rolling-window deferral, limited carry-forward allocation and deferred fulfilment are exercised (`test_carry_forward.py`, `test_year_end.py`, `test_deferred_fulfilment.py`, `test_partial_fulfilment.py`). A provisional unused-certificate snapshot, next-FY preview and recorded-use reconciliation are covered by `test_unused_inventory.py`, `test_carry_forward_preview.py` and `test_carry_forward_reconciliation.py`. | The snapshot, preview and reconciliation are not a confirmed surplus inventory or an eligibility decision. Previous-FY generation is provisionally treated as carry-forward regardless of when ownership was acquired. Deferred fulfilment has restricted certificate eligibility and no inferred deadline or late penalty. |
| BR-10 | Category rates, history multipliers and half-up rupee rounding are tested (`test_environmental_compensation.py`). Year-end EC is connected for II/III and I when RC is met; recorded payments and outstanding EC are visible across closed years (`test_year_end.py`, `test_category_i_year_end.py`, `test_recycling_history.py`). Category IV has an estimate using caller-asserted quantities and history (`test_composting_estimate.py`). | Category I with an RC shortfall and actual Category IV year-end EC are not connected. Previous-history booleans must be supplied; missing history is not silently treated as no shortfall. |
| BR-11 | Paid recycling back-fulfilment is supported for I-III within the documented restrictions, including partial progress and Category III EOL within the old target's remaining EOL cap. The exact one-year anniversary is exercised end to end (`test_refunds.py`, `test_backfill_flow.py`, `test_partial_fulfilment.py`). | The EOL treatment, anniversary inclusivity and refund treatment after partial progress are provisional. Earlier-FY certificates and other excluded certificate cases are not implemented; refund rounding is unconfirmed. |
| Category IV fulfilment | A shortfall and an EC/deferral estimate can be calculated from explicitly caller-asserted, unverified inputs (`test_composting_shortfall.py`, `test_composting_estimate.py`). | The program cannot determine what certificate proves Category IV composting, validate those inputs, close its year or calculate its actual compliance. |

## Integration and evidence limits

- Tests use team-created examples; passing them does not establish correctness against official data or hidden tests.
- `mandatory_edge_review.md` maps the assignment's listed boundary cases to the current tests and records their remaining qualifications.
- `multicategory_compliance.jsonl` and `test_multicategory_compliance.py` exercise RC-first allocation and EC across Categories I and II; `multicategory_example.md` explains the calculation. This is a limited scenario, not a complete integration audit.
- Successful allocation traces now include BR-01 and BR-02 calculations, plus the BR-04 RC target for Category I. They are still partial: standalone calculation commands, other rule events and official error IDs are not fully traced.
- Records exist only for one command-file run. The JSON-lines command grammar and output are provisional.
- The company overview is incomplete; complete fired-rule reporting, official error IDs and the final year-end compliance statement remain outstanding.
- Certificate lifecycle, trading, allocation and their interactions also require full project review; this document does not certify those modules.
- The exact one-year anniversary now uses the 75% bracket as a provisional inclusive interpretation. Confirm it and the other open decisions when the organisers reply.
- The tests can be rerun with `python -m unittest discover -s tests -v`. See `compliance_decisions.md` for decisions to revisit and the linked rule notes for details.

## Next audit steps

Revisit all provisional decisions when authoritative clarification arrives; test the complete multi-category interaction, official examples and expected output when available; and practise explaining and modifying the compliance code using `compliance_viva_guide.md`. A final audit must be repeated after integration and unresolved rule decisions are addressed.

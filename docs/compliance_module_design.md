# PIBO and compliance module: design and integration handoff

This is Joel's contribution to the team design document, describing the Python code currently in the repository. It is not the complete required design PDF or a final compliance certification. The command grammar, some rule interpretations and example data are provisional; `compliance_decisions.md` records the choices that need review.

## Purpose and responsibility

The module records a PIBO's category-wise quantities, calculates its obligations, maintains supported recycling year-end records, and calculates shortfalls and environmental compensation (EC). It records simulated payments and supported later fulfilment, and calculates a provisional refund when an eligible paid shortfall is fully fulfilled. Actual payment, certificate verification and final regulatory compliance are not established by a calculation alone.

## How information moves

```text
PIBO and annual category quantities
        |
        v
BR-01 target base --> BR-02 category target
        |                     |
        +--> current Category I quantity --> BR-04 RC target
                              |
                              v
             certificate allocation records (shared state)
                              |
                              v
           recycling shortfall --> BR-09 deferral decision
                              |
                  if EC applies: BR-10 EC
                              |
                     closed-year record
                              |
             payment and later eligible fulfilment
                              |
         BR-11 provisional refund after full fulfilment
```

The diagram shows dependencies, not permission to reorder dated commands. A recycling year must be allocated before it is closed; later fulfilment requires the existing closed-year record. Category I cannot be closed while RC is short, and Category IV currently has an estimate rather than a closed-year flow.

## Data and interfaces in the current code

| Data or operation | Current location | Input and result |
| --- | --- | --- |
| PIBO and quantities | `src/compliance/pibo.py`, `records.py` | A PIBO has an ID, name, type and quantities keyed by FY start year and category. A recorded zero is valid data; an absent record is different. The command path rejects a new quantity if it would change an existing allocated obligation. |
| Obligations | `target_base.py`, `recycling_targets.py`, `recycled_content.py`, `obligations.py` | BR-01 uses relevant prior quantities; BR-02 calculates category targets; BR-04 calculates RC from the current Category I quantity. The caller supplies an FY number. |
| Allocation input | `src/certificates/allocation.py` | Supported Category I, II and III allocation flows use shared certificate balances and store applied certificate IDs, tonnes and dates in `allocation_states`. These records are consumed by year-end; their full integration must be reviewed. |
| Year-end and deferral | `shortfall_decision.py`, `year_end.py` | `RecyclingYearHistory` stores caller-supplied prior flags and consecutive closed years for one PIBO and category I, II or III. It requires an allocation before closing and keeps the historical shortfall, deferral and EC result. |
| EC and fulfilment | `environmental_compensation.py`, `backfill.py`, `refunds.py` | EC uses category rate, same-category shortfall history and half-up rupee rounding. Later fulfilment changes the shared certificate balance; the supported paid flow requires recorded full EC payment and calculates one unrounded refund only after complete fulfilment. |
| Carry-forward review | `unused_inventory.py`, `carry_forward_preview.py`, `carry_forward_reconciliation.py` | The optional inventory is a snapshot of recorded unused balances. The preview and reconciliation are provisional checks, not proof of eligible surplus. |
| Category IV | `composting_estimate.py`, `shortfalls.py` | A caller-asserted quantity and history can produce an unverified estimate. No evidence of composting is validated and no Category IV year is closed. |

Quantities and money use Python `Decimal`. FY identifiers such as `2026` mean FY 2026-27. Data is held in memory for a single command-file run; it is not a persistent database. See `README.md` for example commands and `compliance_audit.md` for tested scope.

## Rule ownership in this contribution

| Rule | Compliance contribution | Qualification |
| --- | --- | --- |
| BR-01 | Previous quantities and target base | Empty or gapped history and target rounding use documented provisional handling. |
| BR-02 | Recycling percentages and Category IV target calculation | The calendar reference for FY1 and Category IV base are unconfirmed. |
| BR-04 | Category I RC obligation and year-end check | Allocation handles RC-first. An RC shortfall currently blocks closing the entire Category I recycling year. |
| BR-09 | Numerical cap, deferral decision, history and limited later fulfilment | Surplus eligibility, rolling-window interpretation and fulfilment details remain provisional. |
| BR-10 | EC calculation, recorded payment and supported recycling close | Category IV actual year-end and Category I RC-shortfall EC are unresolved. |
| BR-11 | Supported paid back-fulfilment and one refund on completion | Only a limited certificate subset is supported; deadline boundaries and refund rounding remain provisional. |

BR-03, BR-05 to BR-08 and BR-12 also affect integration. The team design must describe and review those certificate and allocation rules and their full lifecycle; this document does not claim that they are complete.

## Integration checks for the team

1. Keep one shared certificate balance: tonnes used for old shortfalls must not be available again for the current target.
2. Keep Category I RC and recycling totals separate. Pass the actual allocation records to year-end and keep an unresolved RC-shortfall case open.
3. Preserve chronological processing and explicitly supplied prior-year history. A missing quantity or history must not silently become zero.
4. Do not treat an unused-inventory snapshot, Category IV caller assertion, provisional refund, or partial rule trace as a verified final result.
5. When merging, check interfaces and tests together, then implement the complete compliance statement and rule-ID/error reporting. Revisit all provisional choices when the organisers reply and compare outputs with official files if supplied.

Run the existing test suite with `python -m unittest discover -s tests`. For an explainable multi-category example, run `python -m src.main examples/multicategory_compliance.jsonl` and read `multicategory_example.md`. The sample is team-created, not official.

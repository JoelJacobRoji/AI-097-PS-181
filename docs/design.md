# AI-097 / PS-181 - Team design document

This document describes the current implementation and explicitly identifies provisional rules. Team review, official sample data and exact error mappings remain outstanding.

## 1. Project and team

The Plastic EPR Credit Compliance Engine calculates plastic-related obligations, processes eligible certificates, and determines recycling shortfalls, environmental compensation (EC) and supported refunds. It is command-file driven and has no required graphical interface. The team selected Python 3.10 or later.

- Joel Jacob Roji (2462333): PIBO obligations and compliance calculations.
- Jyothika Merin Babu (2462334): processor and certificate management, lifecycle and trading.
- Keerthi M (2462335): allocation, command processing and compliance reporting.

These are the agreed module responsibilities. All members contribute to implementation, testing and integration and should be able to explain their work.

## 2. Scope and workflow

The engine registers PIBOs and processors, records annual quantities and validates issued certificates. Dated commands trade and allocate stock, close recycling years, record payments and settle supported historical gaps. Each statement covers one PIBO and FY.

The team command format is provisional. Process one JSON object per nonblank line. A physical line number connects the command, any error and the application journal. Duplicate keys and malformed fields fail before dispatch. A rejected lifecycle action can still observe an actual expiry. Unknown official mappings remain open.

## 3. Entities and shared data

- PIBO: ID, name, type and quantities keyed by financial year and plastic category. A recorded zero differs from a missing quantity.
- Processor: ID, name, annual capacity and capacity used per financial year.
- Certificate: ID, processor, category, type, RC flag, generation date, valid and invalid tonnes, applied tonnes, owner and status.
- Allocation record: certificate ID, category, purpose, applied tonnes and date. Certificate balances are shared so a tonne cannot be used twice.
- Recycling year history: target, applications, shortfall, deferral decision, EC, recorded payments and supported later fulfilment for one PIBO, category and FY.

Financial years use their start year (for example, 2026 means FY 2026-27). Decimal arithmetic is used for quantities and monetary calculations. Records do not persist between command-file runs.

The controller in src/main.py validates commands, stores the working records and calls the domain modules. The certificate package handles issuance, lifecycle and trade. Allocation selects eligible stock. Compliance calculates financial results. Statement queries read those records without spending stock or settling money.

---

## 4. Business rules and implementation boundaries

- BR-01 - Target base: average the previous two FY quantities per category. If fewer than two years of history exist, use the latest available quantity. Tonnes are kept to three decimals. Missing-year gaps and rounding choices remain provisional.
- BR-02 - Recycling targets: FY1 rates are I 50%, II 30%, III 30%, each rising by 10 percentage points annually to caps of 80%, 70% and 60%. Category IV has a 100% end-of-life composting target instead of a recycling target. FY1's calendar mapping and the IV base remain unconfirmed.
- BR-03 - EOL certificates are restricted to Category III and at most 40% of its obligation. The interaction with Category IV composting evidence needs clarification.
- BR-04 - Category I has a separate recycled-content target of 30% of current-FY quantity. Eligible RC tonnes meet this target first. Only excess can meet Category I recycling. The current year-end flow blocks all Category I cases with an RC shortfall.
- BR-05 - Certificates are usable in their generation FY and the following FY. Expiry starts on 1 April of FY+2.
- BR-06 - Processor issuance must respect annual capacity. Excess is invalidated FIFO and a straddling certificate is split into valid and invalid tonnes. The exact FIFO interpretation remains provisional.
- BR-07 - Certificates normally match their category. Category I recycling may meet up to 10% of the Category II target after Category II certificates are exhausted. A carried Category II balance blocked by its cap still blocks substitution provisionally.
- BR-08 - Apply the stated order: certificates expiring this FY, oldest generation date, RC before plain recycling before EOL, then certificate ID ascending. RC-first and category restrictions also apply.
- BR-09 - Surplus valid certificates roll to the next FY, subject to a 10% category-target cap. A shortfall up to 5% may be deferred once per category in any three FYs. Otherwise EC applies to the whole shortfall. The code's prior-generation-year and rolling-window interpretations are provisional. An unused snapshot is not proof of surplus eligibility.
- BR-10 - EC rates per tonne are I 5,000 rupees, II 7,500, III 10,000 and IV 5,000. Use 1.5x for a shortfall in the immediately preceding FY or 2x for both preceding FYs in the same category and round half-up to the rupee per category. Actual Category IV year-end and Category I RC-shortfall EC remain unresolved.
- BR-11 - Later fulfilment with certificates generated after the shortfall FY can produce an EC refund: 75% within one year, 60% within two, 40% within three and 0% later. The same tonnes cannot also fulfil the current FY. The code calculates one provisional unrounded refund after full fulfilment, with restricted certificate eligibility and provisional anniversary treatment.
- BR-12 - A certificate may be transferred once, while unapplied and within its trading period, in whole-tonne lots of at least one tonne. A provisional partial trade splits out a processor-held remainder that cannot be traded again. The buyer pays a 0.5% platform fee plus 18% GST on that fee.

---

## 5. Shared certificate lifecycle and interfaces

The assignment uses ISSUED -> LISTED -> TRANSFERRED -> APPLIED, with EXPIRED and REVOKED terminal. After PR #5 the command adapters in src/certificates delegate to certificate_management. Processor.issue owns the FY capacity ledger. The standalone CapacityManager reads the same processor usage. One command certificate dictionary holds both valid and applied tonnes.

- BR-06 currently accepts zero registered capacity and positive issuance. Within each FY, issue in generation order with same-day ties in command order. A 45 t issue against 40 t available yields 40 valid and 5 invalid tonnes.
- A registered buyer purchases a whole or partial listed valid lot once. A partial trade records the seller's remainder under a new ID. Unused, unexpired certificates can be revoked; applied tonnes cannot be revoked. On INR 10,000 the fee is INR 50 and GST is INR 9. The provisional engine keeps fees unrounded. Command IDs preserve exact text. Standalone convenience lookups trim spaces.
- record_application updates the same balance for current, deferred and paid use. After 30 of the 40 valid tonnes are consumed, 10 remain. A status check at expiry marks this outstanding balance EXPIRED. The 30 t history survives. Fully consumed APPLIED records retain their status provisionally.

## 6. Allocation and year-end decisions

The allocation module filters ownership, source category, date, status and remaining balance before ordering candidates. Each pass respects the applicable RC, EOL, substitution and carried limits. The allocation key combines PIBO, year and destination category. Repeated commands reuse the same cumulative totals.

RecyclingYearHistory requires prior flags and sequential closure on 31 March. Joel's compliance calculations use the recorded target and applied tonnes. A granted deferral prevents EC. Otherwise the category rate and history multiplier apply to the full gap. Only named closed categories enter the total. Unpaid EC, recorded payments and calculated refunds are distinct.

## 7. Historical fulfilment

The provisional paid path requires full recorded EC payment. Only supported eligible certificates generated after the old year and in the fulfilment FY may be used. Prior-FY stock remains excluded until carry treatment is clarified. Completion date determines the single refund, with exact anniversaries included provisionally. Deferred settlement uses separate history without a refund.

A 40 t Category III target permits 16 t EOL. If 10 t was used at closure, only 6 t remains for later EOL. Both paths stage BR-03 checks while planning. Failed plans add no applications or checks. On success the history records checked candidates, while only positive quantities appear in the journal.

---

## 8. Reporting and reconciliation

GET_COMPLIANCE_STATEMENT reads a PIBO and FY in the same run. The journal appends each new application once in command order, including same-day entries and later fulfilment against the old year. It records certificate ID, source, destination, purpose, date and tonnes. A repeated query does not change balances.

- Recorded category checks and certificate provenance supply rule IDs. An expiry observation contributes BR-05 to its own year without replaying an earlier trade. Rejected commands retain their line-level errors. Chronology, capacity and lifecycle error IDs remain provisional.
- A 31 March snapshot can contain 20 t unused, including 6 t expiring on 1 April. Of 14 t compatible by date and type, at most 5 t could count against a 50 t next target. Only later applications establish usage. Reconciliation compares recorded use with the source snapshot and destination cap. Eligibility stays unverified.
- With a 30 t RC target and 40 t flagged, reserve 30 t first. The remaining 10 t plus 40 t plain leaves 10 t against a 60 t recycling target. Category II applies 35 t against 40 t. The two base EC amounts are INR 50,000 and INR 37,500. The team example totals INR 87,500.

## 9. Verification and demonstration

Run python scripts/run_tests.py -v from the repository root. It discovers tests/ and the standalone root modules separately, including certificate integration and reporting tests. Use python -m src.main --fail-on-error examples/compliance_statement.jsonl to reproduce the example.

Team tests cover capacity splits, date boundaries, trade rejection, same-day ordering, RC-first use, exact EOL limits, deferral windows, expiry, isolation and refund anniversaries. The team fixtures demonstrate supported behaviour. Exact organiser output compatibility awaits official files.

## 10. Open decisions and submission

Category I stays open with any RC shortfall. Category IV remains a caller-asserted estimate without verified closure. Confirm FY numbering, FIFO ties, surplus evidence, revocation authority, retained-lot restrictions, refund rounding and official command and error formats. See docs/compliance_decisions.md for owners and decisions.

The reported deadline is 16 January 2027. Check the original organiser thread for updates. Reconcile visible outputs when supplied, review the design, record the five-minute demo from docs/demo_outline.md and add the real video link to the README before submission.

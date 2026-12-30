# AI-097 / PS-181 - Design document (draft)

Status: draft for team review. This describes the intended requirements and current implementation, not a final compliance statement. Official sample data and organiser clarifications were unavailable when prepared. Update this document after integration and before submission.

## 1. Project and team

The Plastic EPR Credit Compliance Engine calculates plastic-related obligations, processes eligible certificates, and determines recycling shortfalls, environmental compensation (EC) and supported refunds. It is command-file driven and has no required graphical interface. The team selected Python 3.10 or later.

- Joel Jacob Roji (2462333): PIBO obligations and compliance calculations.
- Jyothika Merin Babu (2462334): processor and certificate management, lifecycle and trading.
- Keerthi M (2462335): allocation, command processing and compliance reporting.

These are the agreed module responsibilities. All members contribute to implementation, testing and integration and should be able to explain their work.

## 2. Scope and workflow

The intended flow is to register PIBOs and processors; record category-wise annual quantities; ingest and validate certificates; process dated trades and allocations; calculate each year's obligations and shortfalls; decide deferral or EC; process supported later fulfilment and refunds; and print a compliance statement for every PIBO and FY. The actual sequence follows the command file and event dates. Processing is currently in memory, and the JSON-lines input and outputs are provisional.

The current code has limited working slices of these flows. The final compliance statement, full lifecycle and rule-ID/error reporting are not complete. A caller-asserted Category IV estimate is not verified compliance.

## 3. Entities and shared data

- PIBO: ID, name, type and quantities keyed by financial year and plastic category. A recorded zero differs from a missing quantity.
- Processor: ID, name, annual capacity and capacity used per financial year.
- Certificate: ID, processor, category, type, RC flag, generation date, valid and invalid tonnes, applied tonnes, owner and status.
- Allocation record: certificate ID, category, purpose, applied tonnes and date. Certificate balances are shared so a tonne cannot be used twice.
- Recycling year history: target, applications, shortfall, deferral decision, EC, recorded payments and supported later fulfilment for one PIBO, category and FY.

Financial years use their start year (for example, 2026 means FY 2026-27). Decimal arithmetic is used for quantities and monetary calculations. Records do not persist between command-file runs.

## 4. Certificate lifecycle

The assignment describes ISSUED -> LISTED -> TRANSFERRED -> APPLIED, with EXPIRED and REVOKED terminal states. The current implementation covers a limited issued/listed/transferred/applied path and expiry checks. Revocation, partial transfers, remaining lifecycle interactions and exact error rule IDs require further work. The transition handling and any partial-balance status must be reviewed with the team and against organiser clarification.

## 5. Business rules

- BR-01 - Target base: average the previous two FY quantities per category; if fewer than two years of history exist, use the latest available quantity. Tonnes are kept to three decimals. Missing-year gaps and rounding choices remain provisional.
- BR-02 - Recycling targets: FY1 rates are I 50%, II 30%, III 30%, each rising by 10 percentage points annually to caps of 80%, 70% and 60%. Category IV has a 100% end-of-life composting target instead of a recycling target. FY1's calendar mapping and the IV base remain unconfirmed.
- BR-03 - EOL certificates are restricted to Category III and at most 40% of its obligation. The interaction with Category IV composting evidence needs clarification.
- BR-04 - Category I has a separate recycled-content target of 30% of current-FY quantity. Eligible RC tonnes meet this target first; only excess can meet Category I recycling. The current year-end flow blocks all Category I cases with an RC shortfall.
- BR-05 - Certificates are usable in their generation FY and the following FY; expiry starts on 1 April of FY+2.
- BR-06 - Processor issuance must respect annual capacity; excess is invalidated FIFO and a straddling certificate is split into valid and invalid tonnes. The exact FIFO interpretation remains provisional.
- BR-07 - Certificates normally match their category; Category I recycling may meet up to 10% of the Category II target after Category II certificates are exhausted. Cross-category and other allocation interactions require integration review.
- BR-08 - Apply the stated order: certificates expiring this FY, oldest generation date, RC before plain recycling before EOL, then certificate ID ascending. RC-first and category restrictions also apply.
- BR-09 - Surplus valid certificates roll to the next FY, subject to a 10% category-target cap. A shortfall up to 5% may be deferred once per category in any three FYs; otherwise EC applies to the whole shortfall. The code's prior-generation-year and rolling-window interpretations are provisional; an unused snapshot is not proof of surplus eligibility.
- BR-10 - EC rates per tonne are I 5,000 rupees, II 7,500, III 10,000 and IV 5,000. Use the stated previous-shortfall multipliers and round half-up to the rupee per category. Actual Category IV year-end and Category I RC-shortfall EC remain unresolved.
- BR-11 - Later fulfilment with certificates generated after the shortfall FY can produce an EC refund: 75% within one year, 60% within two, 40% within three and 0% later. The same tonnes cannot also fulfil the current FY. The code calculates one provisional unrounded refund after full fulfilment, with restricted certificate eligibility and provisional anniversary treatment.
- BR-12 - A certificate may be transferred once, while unapplied and within its trading period, in whole-tonne lots of at least one tonne. The buyer pays a 0.5% platform fee plus 18% GST on that fee. Current code supports whole-certificate transfers only.

## 6. Current modules and interface boundaries

The command runner is in src/main.py. PIBO and compliance logic lives in src/compliance, while processor, trading and allocation slices live in src/certificates. The runner holds shared dictionaries for PIBOs, processors, certificates, allocation states and year histories during one run.

Category I allocation stores RC and recycling separately. Recycling year-end uses the allocation records and history for the same PIBO and category. Paid back-fulfilment updates the same certificate balances used for current-year allocation. Optional inventory snapshots and carry-forward previews are review aids; they are not final eligibility decisions.

The proposed per-PIBO and FY final statement must include targets, ordered certificate IDs and applied tonnes, carry-forward, shortfalls, EC, refunds and every fired rule ID. This complete output and exact trade/lifecycle error IDs are still outstanding.

## 7. Validation and testing

Run the existing suite with: python -m unittest discover -s tests

The current suite tests arithmetic, invalid inputs, certificate allocation and balances, year-end outcomes, refunds and the assignment's listed boundary scenarios. The multi-category example demonstrates RC-first, certificate order and EC. A shared-balance test verifies that a certificate's tonnes used for an old shortfall are not reused for a current target.

These are team-created examples, not official output comparisons. The mandatory edge-case review and compliance audit in docs explain qualifications. Exact visible expected-output comparison, other branches, complete project integration and a final audit remain to be done.

## 8. Open decisions and submission

The decision log records the current working interpretations. Category I RC shortfall remains unresolved and must not produce year-end EC. Category IV remains an unverified estimate and is not closed. One refund after full fulfilment uses the completion date as Joel's provisional choice. The team must revisit these and other pending questions when 10 SECONDS responds.

Before submission, integrate and review the modules; complete the required flows, statement, rule IDs and error handling; validate against official files if supplied; finalise this design PDF and the complete decision log; update the README; and provide the five-minute demo link. The announced submission deadline is 16 January 2027.

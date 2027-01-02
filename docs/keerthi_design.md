# Allocation, commands and compliance statements

AI-097 / PS-181     |     Keerthi M (2462335)     |     Module design addendum

## 1. Responsibilities and interfaces

Keerthi owns allocation, command validation and the statement. Joel supplies obligations, year-end decisions, payments and refunds. Processor, ownership, capacity and lifecycle records must be reconciled with Jyothika's certificate model at integration.

The command runner keeps PIBOs, processors, certificates, allocations and histories in memory for one input file. A PIBO ID, financial year start and category identify each allocation. Quantities use Decimal at kilogram precision. Financial figures come from the compliance modules.

## 2. Application rules

- BR-01 and BR-02 provide the target base and category targets. Missing history is distinct from zero.
- BR-03 permits Category III EOL within a shared 40% ceiling. The team uses the recycling target provisionally. Category I and II exclusions appear in the trace.
- BR-04 reserves flagged Category I recycling tonnes for the RC obligation first. A 40 t certificate can cover 30 t of RC and then 10 t of recycling.
- BR-05 and BR-06 restrict stock by validity and processor capacity. Available tonnes equal valid tonnes less previous applications.
- BR-07 allows Category I recycling after Category II stock is exhausted, up to 10% of the original Category II target. Repeated commands share the limit.
- BR-08 compares expiry, generation date, type priority and certificate ID within each eligible pass. RC precedes plain recycling and EOL on equal dates.
- BR-09 limits carry and governs deferral. Applied carry and possible future carry are separate report fields. An inventory snapshot supports a preview only.
- BR-10 supplies category EC. BR-11 tracks later fulfilment and refunds. Settled tonnes remain consumed. BR-12 restricts transfer and determines buyer charges.

## 3. Worked allocation example

A 10 t Category III target accepts 1 t of expiring prior-year EOL before 9 t of new recycling. This fits both the 1 t carry cap and the 4 t EOL ceiling. Of the 10 t recycling certificate, 1 t remains available next year. With a second 10 t target and 9 t of new stock, that tonne avoids INR 10,000 of base EC.

## 4. Validation and failure handling

Input checks reject duplicate JSON keys, nonstandard constants, missing fields, malformed identifiers, invalid dates and incorrectly typed flags. Domain modules check quantities, history and legal transitions. RuleError preserves ValueError compatibility while exposing a provisional ID on certificate failures. Rejected commands retain their input line. The caller may stop on the first failure or continue. Detecting expiry may legitimately update a certificate.

## 5. Statement construction

GET_COMPLIANCE_STATEMENT reads one PIBO and FY. ApplicationJournal records newly appended rows after successful commands. Its position is separate for each category, year, PIBO and application source. This preserves same-day order and avoids replaying the first partial fulfilment on the second call.

The statement reuses the company overview and closed reports. Applications include source and destination, purpose, certificate ID, date, command line and tonnes. Rule IDs summarise target calculations, recorded checks and relevant certificate histories. The detailed traces retain repeated decisions. For paid and deferred fulfilment, the planner stages each BR-03 EOL limit check. Successful requests add those checks to the old year before the BR-11 or BR-09 outcome. Only positive quantities enter the application journal.

A separate total includes only named closed categories. Payments and unrounded refunds remain visible separately. In the team example, 10 t of Category I shortfall and 5 t of Category II shortfall produce INR 50,000 and INR 37,500 of EC. The total is INR 87,500.

## 6. Verification and review

The test suite checks exact caps, repeat commands, capacity splits, rejected trades, historical fulfilment, same-day order, PIBO isolation, deterministic CLI output, carry previews and refund snapshots. Run python scripts/run_tests.py at the repository root for both suites.

JSON Lines, rule attribution for lifecycle failures, cap rounding and all examples remain provisional. Category IV fulfilment, Category I EC with an RC deficit and previous-year backfill eligibility remain open. Exact output comparison requires the organiser files. See docs/statement_guide.md for decisions and viva exercises.

## 7. Integration checklist

Run python -m src.main --fail-on-error examples/compliance_statement.jsonl and inspect the last line. Compare the four application entries with the two category totals. Reverse the two allocation commands in a copy to demonstrate the Category II substitution ceiling. With 4 t diverted to Category II, the gaps become 14 t for I and 1 t for II. Gross EC becomes INR 77,500.

PR #5 integrated the shared processor and certificate interfaces. The statement shows expiry in its observation year and distinguishes recorded carry usage from a provisional preview. The overview remains available. Confirm unresolved interpretations before final release.

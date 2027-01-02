# Compliance statement, decisions and viva guide

Keerthi M (2462335), Team AI-097, PS-181

## Run and inspect

From the repository root, run the following in PowerShell.

~~~powershell
python -m src.main --fail-on-error examples/compliance_statement.jsonl
python -m unittest discover -s tests -p test_compliance_statement.py -v
python scripts/run_tests.py
~~~

Append a query to a copy of the input file after the events you want to see.
The runner starts with empty memory each time. An isolated query in a
different run cannot see the original PIBO. Use one query per PIBO and FY.
The team example uses the following provisional JSON object.

~~~json
{"command":"GET_COMPLIANCE_STATEMENT","pibo_id":"P1","fy_start_year":2026,"fy_number":2}
~~~

The runner prints one JSON result per nonblank input line. To inspect just
the last result of the supplied example in PowerShell, use the following.

~~~powershell
$result = python -m src.main --fail-on-error examples/compliance_statement.jsonl | Select-Object -Last 1 | ConvertFrom-Json
$result.applications | Format-Table command_line,category,certificate_id,purpose,tonnes
$result.closed_totals
$result.rule_ids
~~~

## Reading the statement

| Field | Meaning |
| --- | --- |
| categories | I through IV in order. Known targets are available even before allocation. Missing inputs leave dependent fields absent. |
| applications | Actual successful applications in command order, including later fulfilment against this obligation year. The same certificate can have several different quantities or purposes. |
| command_line | Physical line in the input, including blank lines in the count. |
| category and source_category | Destination obligation and source certificate category. They differ on BR-07 substitution. |
| recycling_shortfall and remaining_shortfall | Gap at allocation or close and the outstanding amount after later fulfilment respectively. |
| carry_forward_applied | Earlier-year tonnes used against this FY. |
| carry_out_preview | Provisional upper bound from a closed-year inventory snapshot. The next FY uses actual eligible balances. |
| closed_totals | Only the named closed categories. EC amounts are rupees. The sum of known unrounded refunds is separate and null if none has been calculated. |
| rule_ids | Sorted unique IDs from category targets, recorded evaluations and relevant certificate provenance. Per-category rule_evaluations retain repeated checks. |
| certificate_rule_ids | Certificate history through this FY's purchase or use against this obligation, including later fulfilment. Command errors stay on their own lines. |

For a carry preview, close the year and call SNAPSHOT_UNUSED_CERTIFICATES
at 31 March before later events. See examples/carry_forward_preview.jsonl.
The amount can be unavailable when next-year target inputs are missing.
The statement never claims that all unused tonnes qualify as surplus.

## Decision log for integration

| Decision | Current team implementation and outstanding question |
| --- | --- |
| Input and output | JSON Lines and the statement query are provisional. Compare all six visible expected outputs exactly when supplied. Keep the existing overview command available. |
| Application order | Track successful appends to category records in run_commands. Preserve same-day command order and BR-08 order within each pass. Failed commands add no applications. |
| Missing inputs | Missing targets and missing closures remain distinct from recorded zero. Category IV shows its composting target where known. Its proof and EC policy require clarification. |
| BR-03 and BR-09 | Retain the existing floor to 0.001 t for percentage ceilings and generation-FY interpretation of carry. Confirm the EOL target basis and ownership timing. |
| BR-04 and BR-07 | RC takes priority. Unused Category II carried stock currently blocks substitution. Confirm the shared RC cap and the treatment of RC deficits with Joel. |
| BR-05, BR-06 and BR-12 | RuleError subclasses ValueError and preserves existing error text. Review the [provisional mapping](command_error_handling.md) with Jyothika when integrating certificate models. |
| BR-11 | Reuse Joel's history and refund calculations. Prior-FY certificate eligibility, treatment of partial fulfilment and refund rounding remain open. A blank refund cannot be assumed to equal zero. |
| Scope | Statements are as of the query, including later events already processed. Closed EC totals exclude open categories. A query never triggers a trade, allocation, closure, payment or refund. |

## Five-minute team demo contribution

- First minute. Show the sample input and explain that P1 has 100 t of Category I plastic in the current FY. At 30% its RC obligation is 30 t. The FY2 recycling targets are 60 t for I and 40 t for II.
- Second minute. Show the application list. RC-I contributes 30 t to RC first. The older PLAIN-I then supplies 40 t and RC-I supplies its last 10 t to recycling. The separate 35 t Category II certificate leaves a 5 t gap.
- Third minute. Explain INR 50,000 for the 10 t Category I gap and INR 37,500 for the 5 t Category II gap. Without RC-first reservation, counting all 40 RC tonnes towards recycling could hide the 10 t Category I gap. Merely reordering equally usable stock need not change EC.
- Fourth minute. In a copy of the example interchange allocation lines 19 and 20. II now uses 4 t of PLAIN-I after its own 35 t. I has 36 t plain plus 10 t RC excess. The gaps become 14 t and 1 t, so EC becomes INR 70,000 plus INR 7,500. This changes command order, not the BR-08 ranking within a pass.
- Fifth minute. Run the tests, point out the report status and show the expiry and duplicate-transfer checks. Explain why an old shortfall can receive a later refund without reusing the same tonnes.

## Viva practice

1. Why retain a journal? Sorting by application date loses same-day command order. Each successful operation appends only the previously unseen entries.
2. Why can one ID appear twice? Its 30 t RC use and 10 t recycling use add up to the original 40 t. Summing both applications against both targets would double count.
3. How does BR-08 affect EC? Consider a 10 t III target, 1 t of prior-FY EOL and 10 t of current recycling. The older tonne fits both the 1 t carry cap and the 4 t EOL cap. Applying it first leaves 1 t of recycling for next FY. With another 10 t target and 9 t of new recycling, the carried tonne prevents a 1 t gap. If the earlier EOL was left to expire instead, the gap would cost INR 10,000 at the base rate without deferral. The carry-forward test exercises this example.
4. What would you change when official files arrive? Adapt the input and output layer, confirm rule codes, then compare exact output files without changing the financial calculations to fit examples.

## Hands-on rehearsal

Run these from the repository root. The exercise changes a fresh in-memory
copy of the team example. It leaves trade values fixed and compares gross
EC only. Both allocation commands occur on the same date. BR-08 still
orders candidates within each pass.

~~~powershell
py -m learning.keerthi_viva --quiz
py -m learning.keerthi_viva --rc-tonnes 30
py -m learning.keerthi_viva --rc-tonnes 55
~~~

Predict the two category gaps before each reveal. With 30 t of RC, all
of it goes to the RC obligation. With 55 t, Category I can meet both
obligations and still allow 4 t of substitution in either order. Identify
which certificate supplies that 4 t in each run. The exercise accepts 30
through 125 whole tonnes because this example requires 30 t to close I
and its other certificates already use 75 t of the 200 t processor capacity.

For live coding practice, add a column to show each application's source
category in the show function. Run the 55 t case to check the I-to-II row.

## Historical EOL checks

Under the provisional team interpretation, a 40 t Category III target allows
16 t of EOL across original and later use. If 10 t was applied at close,
a later EOL-only request for 6.001 t fails. A request for 6 t fits exactly.
A further 0.001 t of EOL cannot count against that old obligation.

The old year's rule_evaluations records EOL_LIMIT_CHECK for each eligible
EOL candidate actually checked in a successful plan. CHECKED describes a
decision, not consumption. When the cap is full, another recycling certificate
can satisfy the request while the checked EOL certificate contributes nothing.
A failed plan adds neither checks nor applications. The application journal
shows only tonnes used. The statement reads BR-03 from this history alongside
BR-11 for paid backfill or BR-09 for deferred fulfilment.

Run python -m unittest discover -s tests -p test_compliance_statement.py -v
for the illustrative paid, deferred, rejected, mixed and recycling-only cases.

## Historical processor review before PR #5

Keerthi reviewed Jyothika's processor registry at 240e7e9 against the
command runner at 0112968. All five registry tests passed in isolation.
The following observations are integration questions for team review.

| Input or operation | Current command engine | Jyothika's registration module |
| --- | --- | --- |
| Capacity of 0 t | Accepts registration with no valid issue capacity | Rejects registration |
| Capacity of 1.0001 t | Rejects precision beyond kilograms | Accepts the value |
| Processor ID with surrounding spaces | Preserves spaces | Trims spaces |
| Certificate issuance | Processor.issue tracks FY capacity and returns a certificate | Registered processor stores details only |

PR #5 integrated a shared processor ledger. Command IDs still preserve spaces while registry helpers trim them. See [current interfaces](jyothika_certificate_integration.md).

## Integrated reporting after PR #5

The existing status describes available records. The added year_end_status
marks CLOSED, OPEN, OPEN_RC_SHORTFALL, MISSING_RC_INPUT, UNRESOLVED or a
missing history/allocation. Category IV estimates remain separate caller
assertions. A rejected closure leaves EC unavailable.

- An owned EXPIRY_TRANSITION contributes BR-05 in its observation FY even without a purchase or use then. It does not repeat an earlier BR-12 transfer. Failed actions remain on their own command lines.
- Category III eol_applied is the figure at closure. historical_eol_applied is the sum of later paid and deferred EOL applications. total_eol_applied combines them. Checks alone consume nothing.
- carry_forward_limit and carry_forward_applied refer to the destination FY. carry_forward_review compares carried entries with prior snapshots. Missing evidence requires review and never becomes a zero balance.
- unused_inventory_date dates the captured unused balance. carry_out_preview shows compatible_tonnes, next_recycling_target, limit and max_tonnes. These snapshot values may be stale after later activity. Eligibility remains NOT_VERIFIED even if every application reconciles.
- In the mixed inventory regression, 20 t remain at 31 March. Of that stock 6 t expires the next day. Only 14 t passes the date/type filter, and the 50 t next target caps potential use at 5 t. No statement command consumes stock.

# Five-minute team demonstration plan

Team-created data only. Prepare the terminal at the repository root with the sample files open. Each invocation has its own in-memory state. Use the last output line for the statement. No recording link has been supplied.

| Time | Presenter | Show and explain |
| --- | --- | --- |
| 0:00-0:40 | Joel | Introduce PS-181 and the four categories. Open examples/compliance_statement.jsonl. The two prior 100 t quantities give a 100 t base. FY2 targets are 60 t for I and 40 t for II. Current Category I quantity gives a separate 30 t RC target. |
| 0:40-1:35 | Jyothika | Run the balance example below. Show the 45 t issue split into 40 valid and 5 invalid tonnes, listing, one transfer and 30 t applied. At expiry 10 t remains recorded but cannot be spent. Show the BR-05 event and transfer fees. |
| 1:35-2:40 | Keerthi | Run the statement. Point to the four ordered rows. RC-I supplies 30 t RC and later 10 t recycling. PLAIN-I supplies 40 t and CAT-II supplies 35 t. Explain the 10 t and 5 t gaps. Show the two closed categories and INR 87,500 gross EC. |
| 2:40-3:25 | Keerthi | Run the carry example. Show 10 t unused at closure and a 5 t next-year cap. The preview consumes nothing. The later command applies 5 t. Explain why a snapshot cannot confirm surplus eligibility. |
| 3:25-4:15 | Joel | Run partial_backfill. A 4 t partial fulfilment leaves 6 t to fulfil. Only completion triggers the single INR 45,000 calculated refund on INR 75,000 paid EC. Explain that the balance cannot be spent again. |
| 4:15-5:00 | Team | Show the unified test result and the BR-03 boundary example in the design. Identify unresolved RC, IV and organiser-format questions. Show the team decision log and review status. |

~~~text
python -m src.main --fail-on-error examples/certificate_balance.jsonl
python -m src.main --fail-on-error examples/compliance_statement.jsonl
python -m src.main --fail-on-error examples/carry_forward_preview.jsonl
python -m src.main --fail-on-error examples/partial_backfill.jsonl
python scripts/run_tests.py
~~~

For a shorter display in PowerShell, pipe a command to `Select-Object -Last 1 | ConvertFrom-Json`. Inspect the full sequence when showing intermediate balances. After review, record the demonstration and verify playback before adding the link.

# Provisional recycling summary

Run `python -m src.main examples/recycling_summary.jsonl`. The data and JSON-lines format are illustrative, not the official sample or output format.

`GET_RECYCLING_SUMMARY` collects the closed Category II and III recycling reports for one PIBO and one financial year. Each category is shown separately. A category with no closed report is labelled `NO_CLOSED_REPORT`; this does not mean the target, shortfall or compensation is zero.

In the example, each category has a 30-tonne target and no applied certificates. With no deferral or previous shortfalls, the Category II EC payable is 30 × ₹7,500 = ₹2,25,000 and the Category III EC payable is 30 × ₹10,000 = ₹3,00,000. The first summary is requested after only Category II is closed. The second is requested after both categories are closed.

The summary reflects the information recorded at the time the command is run, including any later recorded payment or eligible back-fulfilment. The original shortfall remains distinct from the remaining shortfall. Earlier command results are snapshots and do not change when later events are processed.

This is not a complete compliance statement: it covers only Category II and III recycling, not Category I, recycled content, Category IV composting, full refunds, complete rule IDs or surplus carry-forward. Its rule trace is partial; see `recycling_rule_trace.md`. It does not infer data for unclosed categories or calculate a company-wide total. All records exist only during the current command-file run.

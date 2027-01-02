# Partial certificate rule trace

Run `python -m src.main examples/certificate_balance.jsonl`. Its `GET_CERTIFICATE_STATUS` results include `rule_evaluations` and `rule_ids_status: PARTIAL`. The example data, commands and output format are illustrative.

The trace records these events for each certificate:

- **BR-06 — issuance capacity check:** when a certificate is issued, the trace records the valid and invalid tonnes, and whether capacity covered all, part or none of the requested quantity. This uses the existing provisional capacity interpretation.
- **BR-05 — listing and transfer date checks:** a successful listing or transfer records the corresponding valid-date check.
- **BR-12 — transfer:** a successful whole or partial transfer records the buyer, trade value, platform fee and GST. A partial transfer also records its tonnes and remainder ID. These values use the existing unrounded fee calculation.
- **BR-05 — expiry transition:** when the existing lifecycle moves an issued, listed, transferred or partially applied certificate with an outstanding balance to `EXPIRED`, the transition and its observation date are recorded once.

A failed trade does not record a successful transfer. However, an attempted trade or listing can discover that a certificate has expired: in that case the action is rejected and the actual expiry transition is recorded. Retrieving status can also trigger that transition. An outstanding partially applied certificate becomes EXPIRED when checked. The original PIBO keeps its application history. An observed expiry contributes BR-05 to the event-year statement even when there was no new trade.

Status results contain copies of the trace as it existed at the time of the command. The trace does not include all certificate checks, rejected operations, allocation decisions or official error IDs. In particular, `CHECK_CERTIFICATE_DATE_CAPACITY` and ordinary status reads do not add a trace entry unless the status read causes the expiry transition. Traces are held in memory for one command-file run, and the official format is not yet known.

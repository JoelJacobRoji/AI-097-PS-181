# Processor capacity and certificate dates

This provisional in-memory slice registers processors and issues certificate records. Capacity is tracked per processor and generation FY, across all plastic categories. Issuance records certificate category, type, RC flag, generation date, valid tonnes and invalid tonnes. A straddling certificate is represented by both quantities under one ID; no separate split IDs have been specified.

For BR-06, the current provisional interpretation accepts earlier generated quantities up to capacity and marks the excess invalid. To prevent later input from retroactively changing an earlier result, the runner rejects out-of-order generation dates within the same processor and FY; same-day records are processed in command order. The assignment's FIFO wording, ties, out-of-order records and split representation were sent for clarification. These choices must be revisited when the official specification arrives.

For BR-05, the expiry date is 1 April of FY+2. The date-and-capacity check returns true only on or after generation, before expiry, and if the certificate has a positive valid quantity. This is not full eligibility: it does not check ownership, lifecycle status, trading, EOL restrictions, recycled-content rules, carry-forward limits, allocation order or prior application. It does not automatically apply certificates to obligations.

Run `python -m src.main examples/processor_certificates.jsonl` for a fictional example. The provisional JSON-lines commands are `REGISTER_PROCESSOR`, `ISSUE_CERTIFICATE` and `CHECK_CERTIFICATE_DATE_CAPACITY`. See the example for fields. Records exist only for the current run. Official formats, error rule IDs and certificate state transitions are not yet implemented.

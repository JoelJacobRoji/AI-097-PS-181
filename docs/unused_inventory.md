# Provisional year-end unused certificate inventory

Run `python -m src.main examples/unused_inventory.jsonl`. The data and JSON-lines format are illustrative, not official.

In the example, a Category II certificate has 50 valid tonnes. The programme applies 40 tonnes to the FY 2026–27 recycling target, leaving 10 tonnes unused. After closing the category, `SNAPSHOT_UNUSED_CERTIFICATES` records those 10 unused tonnes as of 31 March 2027. In the next FY, the existing provisional allocation logic applies 5 tonnes under that year's 10% cap. The earlier snapshot remains 10 tonnes because it records the earlier point in the command sequence.

The command requires a closed Category I, II or III recycling year and the exact 31 March year-end date. It records, for the requested PIBO and source category, owned `TRANSFERRED` or `APPLIED` certificates with a positive unused valid quantity and date validity on that day. Each entry includes its ID, type, RC flag, generation date, expiry date and unused valid tonnes. The total is the sum of those quantities. A year with no snapshot is marked `NOT_CAPTURED`; a captured empty inventory is different and has a total of `0.000`.

## Important limits

- The inventory is **not an official surplus or carry-forward eligibility decision**. For example, a certificate can be valid on 31 March but expire on 1 April. Its unused balance appears in this inventory but cannot be used after expiry. Category, EOL, RC, carry-forward caps, ownership and other rules must still be considered.
- The snapshot reflects the commands processed when it is requested. Run it after all relevant year-end transactions and allocations. A later command entered with an earlier date can make the snapshot incomplete; rerun the snapshot if the data changes and no later events prevent it. Previously returned results remain snapshots of their own request.
- The programme rejects capture if later allocation or financial events for the PIBO, or later events for any currently owned certificate, make the earlier state unreliable to reconstruct. It does not reconstruct missing event history. This conservative guard can reject a capture even when a later certificate event involves another category.
- The current allocation cap still uses the documented provisional prior-generation-year interpretation; it does not use this inventory as proof of carry-forward. `carry_forward_surplus_status` remains `NOT_IMPLEMENTED` until the surplus and ownership questions are resolved.
- A separate preview can compare this snapshot with the next year's cap and expiry dates. It is not live availability or a confirmed carry-forward allocation; see `carry_forward_preview.md`.
- A separate reconciliation can compare recorded next-year carried applications against the snapshot and the existing provisional cap. It does not prove surplus eligibility; see `carry_forward_reconciliation.md`.
- Category I can be closed only when its RC target is met. Category IV inventory and fulfilment are not supported. No official expected output, error rule IDs or cross-run persistence is provided.

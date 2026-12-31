# Provisional carry-forward reconciliation

Run `python -m src.main examples/carry_forward_reconciliation.jsonl`. The data and command format are illustrative, not official.

In the example, the FY 2026–27 snapshot records 10 unused tonnes of certificate C1. In FY 2027–28, the existing allocation logic records 5 carried tonnes against a 50-tonne Category II recycling target. The reconciliation compares the recorded 5 tonnes with the 10-tonne source snapshot and the provisional 10% cap of 5 tonnes. Both comparisons match the recorded data.

`RECONCILE_CARRY_FORWARD` takes a PIBO ID and the **destination** `fy_start_year`. It reviews applications that the existing allocation code marked `carried_forward` for Categories I, II and III in that FY. It does not allocate, reject or change certificates.

For each destination category, `cap_checks` compares the logged carried tonnes with the recorded carry total and the existing provisional cap. Category I uses the same shared RC/recycling cap basis as the current allocator. For each certificate, the report adds its recorded carried uses across destination categories before comparing them with the snapshot of its source category in the prior FY. This matters when a Category I certificate is used for both Category I and the limited Category I-to-II exception. Application entries are sorted for display by date, destination and purpose; the report does not reconstruct command order for events on the same date.

## How to read the result

- `NO_ALLOCATIONS`: no supported-category allocations were recorded for that PIBO and FY.
- `NO_CARRIED_APPLICATIONS`: allocations exist but none is recorded as carried, and the recorded carry totals match.
- `MATCHES_RECORDED_DATA`: the recorded carried applications match their available snapshots and the provisional cap checks. It is **not** a declaration of legal eligibility or full compliance.
- `REVIEW_REQUIRED`: a source snapshot is missing, a certificate is absent from its snapshot, recorded use exceeds the snapshot, an application is on/after the recorded expiry, source categories conflict, or a cap/total check fails. A certificate absent from a snapshot may also indicate incomplete or later-entered data; it is not automatically declared invalid.

Per-certificate statuses explain the comparison: `NO_SOURCE_SNAPSHOT`, `NOT_IN_SOURCE_SNAPSHOT`, `EXCEEDS_SNAPSHOT_BALANCE`, `EXPIRED_AT_APPLICATION`, `INCONSISTENT_SOURCE_CATEGORY` or `MATCHES_RECORDED_SNAPSHOT`. Per-category cap checks identify a carry-total mismatch or a recorded amount above the provisional cap.

## Limits

The reconciliation checks only applications already labelled as carried by the existing code. It does not independently verify all certificate eligibility, reconstruct missing events, prove that a year-end snapshot was complete, or establish whether an acquired certificate legally counts as surplus. It does not re-evaluate the EOL, RC-first or cross-category rules. The snapshots and the carry-forward classification are provisional, and `eligibility_status` remains `NOT_VERIFIED`. Official error IDs, official output and final carry-forward rules still require clarification.

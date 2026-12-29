# Provisional carry-forward preview

Run `python -m src.main examples/carry_forward_preview.jsonl`. The data and command format are illustrative, not official.

The example snapshots 10 unused Category II tonnes at the end of FY 2026–27. The next FY's provisional recycling target is 50 tonnes, so its 10% cap is 5 tonnes. The snapshot contains 10 tonnes that pass this preview's date and type checks. Therefore its mathematical upper bound under the cap is 5 tonnes. The later allocation command in the example applies 5 tonnes under the existing provisional allocation rules.

`PREVIEW_CARRY_FORWARD` requires a closed Category I, II or III year and a previously captured unused-certificate snapshot. Supply `fy_start_year` for the closed year and `next_fy_number` for the following year. The next FY number must follow the source FY number and match any existing allocations for that next FY. The next target uses the existing provisional obligation calculations; for Category I these currently require the next FY's Category I quantity for the separate RC obligation.

The preview:

1. Calculates the next recycling target and floors its 10% cap to 0.001 tonne, as the existing provisional allocation code does.
2. Marks captured certificates expiring on or before 1 April of the next FY as `EXPIRED_AT_FY_START`.
3. Checks certificate type against the existing same-category allocation subset. For example, Category II EOL is not counted; supported Category III EOL is included in the date/type upper bound.
4. Reports the smaller of the cap and the captured date/type-compatible tonnes as `max_under_cap_before_other_rules`.

## What the preview does not establish

This is **not an allocation or a confirmed surplus decision**. It does not consume certificates, check their live balance after the snapshot, determine RC-first allocation, apply the Category III EOL cap, handle Category I-to-II substitution, or account for other allocations. Its `not_live_availability` flag is true even if it is requested after a later allocation. The actual amount usable may be lower.

The inventory reflects commands processed when it was captured and can be incomplete if earlier-dated transactions were entered later. It is the caller's responsibility to capture it after relevant transactions; see `unused_inventory.md`. Acquisition-date treatment, the official definition of surplus, rounding and exact output remain unconfirmed. The existing allocation flow does not use this preview as proof of eligibility, and `carry_forward_surplus_status` remains `NOT_IMPLEMENTED`.

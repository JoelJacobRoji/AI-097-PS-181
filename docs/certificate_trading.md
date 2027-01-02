# Certificate trading and revocation

Run `python -m src.main --fail-on-error examples/partial_trade_revocation.jsonl` for a team-created example. These operations are provisional; the official command grammar, fee rounding, revocation authority and transition rules remain unconfirmed.

The example processor issues 20 tonnes against 15 tonnes of capacity: 15 are valid and 5 invalid. It lists the certificate and transfers 6 valid tonnes to a registered PIBO. The buyer keeps certificate `C1` for 6 tonnes. The processor retains a separate `C1-REST` record for 9 valid and 5 invalid tonnes. A 10,000-rupee trade value results in a 50-rupee platform fee plus 9 rupees GST.

## Commands and current policy

- Whole-certificate trade: use `TRANSFER_CERTIFICATE` without `tonnes`. The complete valid balance must be a whole-tonne lot of at least one tonne.
- Partial trade: supply `tonnes` as a whole-tonne lot of at least one and smaller than the valid balance, together with a new, unique `remainder_certificate_id`. `trade_value` is the total value of the transferred lot, supplied by the caller.
- The initial seller is the issuing processor. The transferred original record belongs to the buyer; the new remainder retains the processor ID and has `owner_id` null, meaning no PIBO owns it. Its `parent_certificate_id` links it to the original.
- The team's conservative one-transfer interpretation permits one partial trade of the original certificate. The retained remainder cannot be listed or transferred again. It can expire or be revoked. Confirm this restriction and seller representation with the organisers.
- The buyer's portion may be allocated under the existing eligibility rules. Neither part can use the invalid tonnes or the other's valid tonnes. Existing capacity is not increased by splitting.
- `REVOKE_CERTIFICATE` takes `certificate_id` and `on_date`. Under Joel's provisional choice it revokes only an entirely unapplied, unexpired certificate in ISSUED, LISTED or TRANSFERRED state. REVOKED is terminal. A rejected revocation never reverses applied tonnes. This in-memory command does not authenticate an authority, and no official revocation rule ID was supplied.
- Rejected trade or lifecycle commands with no established rule mapping explicitly return a null `rule_id` and `rule_id_status: UNRESOLVED`; this is not an official error format or invented rule ID.

Certificate events for each record must be processed in date order. The allocator must still check ownership, category, date and limits. The system does not transfer money; fee amounts remain unrounded pending clarification.

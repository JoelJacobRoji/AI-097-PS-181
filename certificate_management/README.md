# Certificate Management and Trading

Developer: Jyothika Merin Babu
Team: AI-097
Project: PS-181

## Business Rules

- BR-05: Certificate validity and lifecycle.
- BR-06: Processor registration and annual capacity.
- BR-12: Certificate trading and transaction fees.

## Modules

- processor.py: Processor registration and capacity validation.
- certificate.py: Certificate data model and financial-year validity.
- capacity.py: Certificate ingestion, capacity tracking and splitting.
- lifecycle.py: Listing, transfer, application and expiry transitions.
- trading.py: Trade eligibility, platform fee, GST and transaction trace.

## Testing

- Processor registration: 5 tests.
- Certificate validity: 6 tests.
- Capacity management: 7 tests.
- Certificate lifecycle: 8 tests.
- Certificate trading: 12 tests.

Before integration, all 38 independent tests and 311 team tests passed.
The command engine now delegates to the shared package; see
[certificate integration handoff](../docs/jyothika_certificate_integration.md)
for interface changes and verification.

## Pending Clarifications and Integration

- Confirm FIFO invalidation direction and handling of out-of-order issuance.
- Confirm partial certificate trading rules.
- Confirm trading fee rounding and zero-value trade policy.
- Confirm revocation conditions and fully applied certificate expiry.
- Confirm exact lifecycle error rule IDs.
- Retest reporting and year-end behavior with Keerthi after the integration PR is merged.
- Verify official sample inputs and expected outputs when available.

Current implementation follows provisional chronological issuance,
one whole or partial trade with a processor-held remainder, unused-only
revocation and unrounded fee calculations. See docs/certificate_trading.md.

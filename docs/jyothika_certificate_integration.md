# Certificate integration handoff (BR-05, BR-06, BR-12)

## What changed

- The command-facing imports in `src/main.py` remain unchanged. The
  `src/certificates/processor.py` compatibility interface exposes the same
  `Certificate` class as `certificate_management.certificate` and delegates
  processor issuance to the shared processor implementation.
- Each processor owns one FY capacity ledger (`used_capacity` and
  `last_generation_date`). The standalone registry and CapacityManager
  use that processor ledger rather than maintaining another capacity ledger.
  The command runner retains its existing global certificate-ID dictionary;
  standalone CapacityManager retains its own certificate lookup for its
  independent use, not as a second ledger in the runner.
- `Certificate.update_expiry()` and `list_for_trade()` delegate to the shared
  lifecycle functions. Shared lifecycle functions use `src.rule_error.RuleError`.
- The command trading interface delegates to the shared trade function.
  `calculate_trade_fees()` retains Decimal arithmetic with no final rounding.
  Arithmetic errors still produce the runner's existing Decimal error response.
- Allocation of Categories I, II and III and historical/deferred fulfilment call
  `record_application()` instead of assigning applied tonnes/status/date directly.
  Allocation eligibility, ordering, EC and reporting logic remain unchanged.
- The command runner still checks that the buyer is a registered PIBO before
  trading; allocation eligibility remains the caller's responsibility.

## Compatibility for Keerthi

No command grammar, statement fields, year-end behavior or certificate field
names changed. The existing methods, annual_capacity attribute and rule-event
keys are retained. Listing and transfer date checks, the BR-06 issuance trace
and the BR-12 completed trade trace are now produced by the shared logic.

An outstanding partially applied certificate changes to EXPIRED when checked
on or after its expiry date. For 15 valid tonnes with 10 applied, the status
is EXPIRED and applied/unused valid tonnes remain 10.000/5.000. The unused
quantity is historical balance, not usable stock. Allocation and historical
fulfilment still check date, status and balance; expiry is not a reversal of
past applications. The expiry event includes BR-05 and is recorded once.

The command engine retains exact identifier strings (including surrounding
spaces) to avoid breaking existing lookups, with all-blank IDs rejected.
Standalone registry/manager convenience methods retain their prior trimming
of supplied identifiers; shared records preserve the IDs provided to them.
This is an interface compatibility choice, not an official normalization policy.

## Provisional business-rule decisions and unresolved items

- Capacity: non-negative, finite Decimal/string representable to 0.001 t;
  zero capacity permits registration but produces no valid issuing capacity.
  Issuance still requires positive tonnes. FIFO interpretation unchanged:
  earlier accepted generation dates first, reject out-of-order dates within
  a processor/FY, and same-day processing in command order. Registration
  no longer accepts extra fractional precision (e.g. 1.0001).
- Fully consumed APPLIED certificates retain their status after expiry;
  the date check returns false. Confirm this with the team/organisers.
- Joel selected unused-only revocation and one partial whole-tonne trade.
  `REVOKE_CERTIFICATE` is available for unused, unexpired certificates;
  authority and official error mappings remain unresolved.
- A partial trade assigns the selected lot to the buyer and creates a
  separate processor-held remainder. Under the provisional one-transfer
  interpretation, that remainder cannot be traded again. See
  `certificate_trading.md`. Fee rounding and zero-price trades remain provisional.
- BR-05 is used for expiry/date ordering, BR-06 for capacity/no valid tonnes
  and BR-12 for unsupported trade eligibility; expiry takes priority when
  the certificate has transitioned to EXPIRED. Application-state/balance
  errors with no settled rule ID retain the existing provisional unspecified
  mapping. Malformed input retains separate validation errors. Exact official
  error IDs, command grammar and visible expected outputs remain unverified.

## Verification

Baseline (main f9b6314): 311 team-directory tests and 38 root tests passed.
Integration tests cover shared model, shared capacity ledger, capacity
precision/zero, 15/10/5 expiry, fully consumed status, applied trade rejection
and identifier compatibility. Existing allocation and backfill tests check
shared balance and no reuse. Run both suites:

    python -m unittest discover -s tests -q
    python -m unittest test_processor test_certificate test_certificate_capacity test_certificate_lifecycle test_certificate_trading -q

After PR #5, 318 engine and 38 root tests passed on merged main. The reporting branch adds ten cases covering observed expiry, statement scope, rejected trades, carry evidence and historical totals. Run `python scripts/run_tests.py` for both suites.

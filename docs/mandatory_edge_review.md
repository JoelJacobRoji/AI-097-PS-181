# Preliminary review of the assignment's edge cases

This is a review of the current implementation and team-created tests. It is not verification against the organisers' sample files or a final project sign-off.

| Assignment edge case | Existing evidence | Qualification |
| --- | --- | --- |
| One FY of placed-on-market history | `test_target_base.py` and `test_obligations.py` cover the single-quantity calculation and fallback. | No-history and gaps remain provisional. |
| Certificate generated on 31 March | `test_required_edges_integration.py` applies an eligible portion in the following FY, then checks that a separate certificate cannot be traded on 1 April of FY+2. | The example applies 3 tonnes because the existing provisional carry-forward cap is 10% of a 30-tonne target. Official error rule IDs are not yet printed. |
| Processor capacity crossed mid-certificate | `test_processor_certificates.py` checks valid and invalid portions of a straddling certificate. | The FIFO interpretation and split representation remain provisional. |
| Category III EOL reaches exactly 40% | `test_category_iii_allocation.py` checks an application at the limit and excludes the excess. | EOL interactions and rounding choices remain provisional. |
| Second 5% deferral in three FYs | `test_year_end.py` checks the second request against the existing rolling-window interpretation. | The exact three-FY interpretation remains unconfirmed. |
| Fulfilment on the one-year anniversary | `test_backfill_flow.py` covers full Category II back-fulfilment on the anniversary; `test_refunds.py` covers all three anniversaries and the following days. | Anniversary inclusion and partial-refund treatment are provisional. |
| Trade of a partially applied certificate | `test_required_edges_integration.py` verifies rejection and that ownership and quantities remain unchanged. | Under the current lifecycle the certificate has already transferred once; the rejection does not establish the official error rule ID. |
| Trade of a certificate transferred once | `test_trading.py` checks that a second transfer is rejected. | The exact lifecycle and error rule ID remain unconfirmed. |

The same integration test file checks that selected command files produce the same results on repeated runs. These tests exercise the current command implementation, not the unavailable official command grammar or expected output. See `compliance_audit.md` and `compliance_decisions.md` for open items.

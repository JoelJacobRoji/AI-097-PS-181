# Certificate listing and trading

This provisional flow lists an issued certificate, transfers all its valid tonnes to a registered PIBO once, records the buyer as owner and calculates the platform fee and GST. The fee is 0.5% of trade value and GST is 18% of the fee. Amounts are returned without rounding because the official fee rounding policy is not yet specified.

The current interpretation follows `ISSUED → LISTED → TRANSFERRED` and treats the first transfer as the handover from the processor to the buyer. It requires the complete valid quantity to be a whole-tonne lot of at least one tonne. Partial transfers, initial ownership and possible alternative transitions were sent for clarification; this limited approach is provisional, not a claim that fractional certificates can never be partially traded. Certificate events for one record must be processed in date order.

On a status check, listing or transfer at or after expiry, an outstanding certificate is marked `EXPIRED` and cannot be listed or transferred. Expiry is updated when an event or status check is processed, not by a background scheduler. The runner verifies that a buyer PIBO exists. `transfer_certificate` itself requires the caller to perform that check.

Separate limited allocation flows support application and partial application. Revocation, history persistence and official rule-ID errors are not yet implemented. Certificate status includes a partial trace of capacity, date and completed transfer events; see `certificate_rule_trace.md`. Do not use these provisional operations as a complete compliance decision.

Run `python -m src.main examples/certificate_trade.jsonl` to see a fictional example. The commands are `LIST_CERTIFICATE`, `TRANSFER_CERTIFICATE` and `GET_CERTIFICATE_STATUS`, after registering the processor, PIBO and certificate. See the example for fields. The sample trade value of 20,000 yields a fee of 100, GST of 18 and total fee of 118, before any eventual official rounding rules.

# Provisional deferred recycling fulfilment

Run `python -m src.main examples/deferred_fulfilment.jsonl`. The data and command format are illustrative, not official.

The example's Category II recycling target is 40 tonnes, with 38 tonnes applied. The 2-tonne shortfall is 5% of the target. The program grants the requested deferral because the example's supplied history shows no recent deferral, so EC payable for that shortfall is zero. Later, a 2-tonne eligible certificate is applied through `FULFIL_DEFERRED_RECYCLING`. The original year-end shortfall remains 2 tonnes in the history; the remaining shortfall becomes zero. The certificate's applied balance is updated, so those same tonnes cannot also fulfil the current year's target.

This operation is separate from paid-EC back-fulfilment: it does not record a payment or calculate a refund. The report shows `deferred_fulfilled_tonnes`, `deferred_fulfilled_on` and `deferred_applications`. The BR-09 trace records the successful full fulfilment. Fulfilling a deferred shortfall does not erase the fact that the original year had a shortfall and used a deferral when later history is evaluated.

## Provisional scope

- The operation handles only a deferred Category I, II or III recycling shortfall, after the old FY ends. It can record partial progress using the optional `tonnes` field; see `partial_fulfilment.md`. Category I year-end is available only when its RC obligation is already met.
- It accepts owned, available, valid same-category recycling certificates generated in the FY of fulfilment. It also accepts non-RC Category III EOL within the old target's remaining 40% EOL limit, counting original and later EOL use together. Category I RC certificates, previous-FY certificates and cross-category substitution remain excluded. These choices are provisional. The plan for the requested quantity is checked before any certificate tonnes change.
- The brief does not specify a fulfilment deadline for a deferred shortfall. This provisional operation does not impose a deadline or calculate later penalties. Those details, eligibility and partial fulfilment treatment require clarification before the flow can be considered complete.
- The existing rolling three-FY deferral interpretation is provisional. Category IV fulfilment, official error IDs, official output and persistence remain unimplemented.

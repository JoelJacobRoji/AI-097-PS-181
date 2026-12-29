# Provisional Category I year-end

Run `python -m src.main examples/category_i_year_end.jsonl`. This is fictional data in the team's provisional command format.

Category I has two obligations: recycled content (RC) and recycling. This flow closes the recycling year only when the RC obligation has already been fully met. If RC remains short, closing is rejected because its effect on Category I EC is unresolved. The allocation stays open so more certificates can be applied.

In the example, the RC target is 30 tonnes and the recycling target is 50 tonnes. A 40-tonne RC certificate contributes 30 tonnes to RC and 10 tonnes to recycling; another certificate contributes 30 tonnes to recycling. Recycling therefore has a 10-tonne shortfall. With no previous shortfall and no requested deferral, EC payable is 10 × ₹5,000 = ₹50,000. The closed report preserves both RC and recycling application records, but its `target`, `applied` and `shortfall` fields describe recycling; RC figures are separate.

The same explicit prior-history inputs, provisional rolling deferral interpretation and EC calculation used for Categories II and III also apply here. After closing, the year cannot be allocated again. `GET_CATEGORY_I_ALLOCATION_REPORT` remains an allocation snapshot; the company overview shows the closed year where available.

The example records full EC payment and uses a later Category I **non-RC** recycling certificate to fulfil the entire recycling shortfall. The provisional restriction to non-RC certificates avoids deciding how BR-04 RC-first should apply to later RC certificates. Within one year the unrounded refund due is ₹50,000 × 75% = ₹37,500. Those certificate tonnes cannot also be used for the current year. No money is actually transferred.

This is not a complete Category I compliance decision. RC shortfall and its EC treatment, partial back-fulfilment, broader deferred-shortfall fulfilment, earlier-FY backfill certificates, official error IDs and exact output remain unresolved or unsupported. A separate limited deferred-fulfilment flow is described in `deferred_fulfilment.md`. See `recycling_year_end.md` and `recycling_backfill.md` for the shared limits.

# Protecting an allocated obligation

Run `python -m src.main examples/quantity_consistency.jsonl`. The example deliberately includes a rejected command.

Suppose a PIBO initially has only 100 tonnes recorded for the previous FY. Under the current provisional BR-01 fallback, its Category II FY2 recycling target is 40 tonnes. If 200 tonnes are later added for the other previous FY, the base would change to (200 + 100) ÷ 2 = 150 tonnes and the target would change to 60 tonnes. Already allocated certificates or an already closed year would then refer to a different obligation.

For `RECORD_QUANTITY`, the command runner first checks a proposed record against existing allocations for the same PIBO and category. It rejects the record if it would change the target base or the recorded recycling, composting or RC obligation. The original records and allocations are preserved. It also rejects the record if an existing allocation was already inconsistent with the recorded obligations.

The guard allows new records that do not change existing obligations, such as an unrelated category or a later financial year. To change historical data that affects an existing allocation, correct the input and rerun the in-memory command file from the beginning. This project does not yet provide a correction or rollback workflow.

This guard operates in the command runner through `record_quantity_safely`; direct use of `Pibo.record_quantity` alone does not consult allocation state. It protects the current provisional target calculation, including its history fallback and rounding assumptions, rather than confirming those assumptions as official rules.
